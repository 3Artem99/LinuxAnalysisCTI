"""Самопроверка хронологии AIT в Xubuntu, работа 06."""

import csv
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from tools.analysis.check_timeline import AUDIT, AUTH, TEMPLATE, WEB, check, expected_times


class TimelineTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "timeline.csv"
        with TEMPLATE.open(encoding="utf-8-sig", newline="") as src:
            self.header = next(csv.reader(src))
        self.rows = [
            ["2022-01-24T03:59:48Z", WEB, "8529", "HTTP 200"],
            ["2022-01-24T04:37:25Z", WEB, "8530", "HTTP 200"],
            ["2022-01-24T04:37:40Z", AUTH, "145", "su www-data → jhall"],
            ["2022-01-24T04:37:40.627+00:00", AUDIT, "1863", "USER_START"],
            ["2022-01-24T04:37:58Z", AUTH, "149", "sudo"],
            ["2022-01-24T04:38:06Z", AUTH, "150", "sudo"],
            ["2022-01-24T04:38:06.239Z", AUDIT, "1864", "USER_CMD"],
        ]
        for row in self.rows:
            row.extend(["поле", "оценка", "другая версия", "нужно проверить"])

    def save(self, rows, sep=","):
        with self.path.open("w", encoding="utf-8-sig", newline="") as out:
            writer = csv.writer(out, delimiter=sep, quoting=csv.QUOTE_ALL)
            writer.writerow(self.header)
            writer.writerows(rows)

    def test_intervals(self):
        times = expected_times()
        su = datetime.fromisoformat(times[AUTH, 145])
        for line, seconds in [(8529, 2272), (8530, 15)]:
            self.assertEqual((su - datetime.fromisoformat(times[WEB, line])).total_seconds(), seconds)

    def test_read_only_and_no_labels(self):
        self.rows[0][1] = "AIT-v2.0/gather/intranet_server/logs/" + WEB
        self.rows[1][1] = "intranet_server/logs/" + WEB
        self.rows[3][3] = 'USER_START, acct="jhall"'
        self.save(self.rows)
        before = self.path.read_bytes()
        with patch.object(ZipFile, "open", autospec=True, side_effect=ZipFile.open) as opened:
            self.assertEqual(check(self.path), 7)
            self.assertEqual(len(opened.call_args_list), 3)
            for call in opened.call_args_list:
                self.assertIn("/gather/", call.args[1])
        self.assertEqual(self.path.read_bytes(), before)

    def test_precision_and_order(self):
        # auth.log не определяет порядок событий внутри одной секунды.
        self.rows[2], self.rows[3] = self.rows[3], self.rows[2]
        self.save(self.rows)
        check(self.path)
        self.rows.insert(4, ["2022-01-24T04:37:40.603Z", AUDIT, "1860", "USER_AUTH",
                             "PID", "высокая", "штатный вход", "инициатор"])
        self.save(self.rows)
        with self.assertRaisesRegex(ValueError, "A6 .*порядке"):
            check(self.path)

    def test_cell_hints(self):
        for idx, col, wrong in [
            (0, 0, "2022-01-24T06:59:48+03:00"), (2, 0, "2022-01-24T04:37:40.603Z"),
            (3, 0, "2022-01-24T04:37:40Z"), (1, 1, "access.log"), (2, 1, "labels/" + AUTH),
            (1, 2, "8529"), (2, 2, "1863"), (3, 2, "1863.0"), (0, 3, ""), (5, 7, "   "),
        ]:
            with self.subTest(row=idx, col=col, value=wrong):
                rows = [r.copy() for r in self.rows]
                rows[idx][col] = wrong
                self.save(rows)
                with self.assertRaisesRegex(ValueError, f"^{'ABCDEFGH'[col]}{idx+2} "):
                    check(self.path)

    def test_required_events_and_csv_shape(self):
        for rows in ([], self.rows[:-1], self.rows[:-1] + [self.rows[-1][:-1]],
                     self.rows[::-1], self.rows[1:]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                self.save(rows)
                check(self.path)
        self.save(self.rows, ";")
        with self.assertRaisesRegex(ValueError, "запятая"):
            check(self.path)
        self.save(self.rows[:4] + self.rows[-1:])
        self.assertEqual(check(self.path), 5)
