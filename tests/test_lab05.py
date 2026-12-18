"""Самопроверка работы 05 на учебной выборке AIT."""

import csv
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from tools.analysis.check_audit import TEMPLATE, check, expected_rows


class AuditReportTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "audit.csv"
        with TEMPLATE.open(encoding="utf-8-sig", newline="") as src:
            header = next(csv.reader(src))
        self.rows = [
            header,
            ["auth.log", "145", "Jan 24 04:37:40", "2022-01-24T04:37:40+00:00",
             "27950", "-", "Successful su", "jhall", "Год и смещение по Audit, исходный пользователь www-data"],
        ]
        for offset, (ms, kind) in enumerate([
            ("603", "USER_AUTH"), ("603", "USER_ACCT"), ("615", "CRED_ACQ"), ("627", "USER_START")
        ]):
            self.rows.append([
                "audit.log", str(1860 + offset), "1642999060." + ms, f"2022-01-24T04:37:40.{ms}+00:00",
                "27950", str(2226 + offset), kind, "jhall", "/bin/su на /dev/pts/1",
            ])

    def save(self, rows, sep=","):
        with self.path.open("w", encoding="utf-8-sig", newline="") as dst:
            csv.writer(dst, delimiter=sep, quoting=csv.QUOTE_ALL).writerows(rows)

    def test_distinct_events_at_same_instant(self):
        original = expected_rows()
        first, second, _, last = [original["audit.log", str(n)] for n in range(1860, 1864)]
        self.assertEqual(first[1], second[1])
        self.assertNotEqual(first[3], second[3])
        elapsed = datetime.fromisoformat(last[1]) - datetime.fromisoformat(first[1])
        self.assertEqual(elapsed.total_seconds(), 0.024)

    def test_reordered_and_read_only(self):
        self.rows[4][0] = "audit/audit.log"
        self.rows[4][3] = self.rows[4][3].replace("+00:00", "Z")
        self.save(self.rows[:1] + self.rows[1:][::-1])
        before = self.path.read_bytes()
        check(self.path)
        self.assertEqual(self.path.read_bytes(), before)

    def test_points_to_wrong_cell(self):
        for idx, col, wrong in [
            (2, 0, "http.log"), (2, 1, "145"), (2, 2, "1.642999E+09"),
            (1, 3, "2022-01-24T04:37:40.603+00:00"), (2, 3, "2022-01-24T07:37:40.603+03:00"),
            (1, 4, "957"), (1, 5, "2226"), (3, 5, "2226"), (3, 6, "USER_AUTH"),
            (2, 7, "www-data"), (2, 8, "   "),
        ]:
            with self.subTest(row=idx, col=col):
                rows = [r.copy() for r in self.rows]
                rows[idx][col] = wrong
                self.save(rows)
                with self.assertRaisesRegex(ValueError, f"^{'ABCDEFGHI'[col]}{idx+1} "):
                    check(self.path)

    def test_size_separator_and_duplicate(self):
        for rows in ([], self.rows[:-1], self.rows + [self.rows[1]], self.rows[:-1] + [self.rows[2]],
                     self.rows[:-1] + [self.rows[-1][:-1]]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                self.save(rows)
                check(self.path)
        self.save(self.rows, ";")
        with self.assertRaisesRegex(ValueError, "запятая"):
            check(self.path)
