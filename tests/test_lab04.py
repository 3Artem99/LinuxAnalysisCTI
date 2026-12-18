"""Проверка самоконтроля бланка http.csv, работа 04."""

import csv
import tempfile
import unittest
from pathlib import Path

from tools.analysis.check_http import check


class HttpReportTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "http.csv"
        template = Path(__file__).resolve().parents[1] / "labs/04-web-server/data/http.csv"
        with template.open(encoding="utf-8-sig", newline="") as src:
            self.rows = list(csv.reader(src))
        for row, numbers in zip(self.rows[1:], [
            [7619, 22, 7641], [58, 799, 857], [18, 14, 32], [7695, 835, 8530]
        ]):
            row[1:] = numbers

    def save(self, rows, sep=","):
        with self.path.open("w", encoding="utf-8-sig", newline="") as dst:
            csv.writer(dst, delimiter=sep, quoting=csv.QUOTE_ALL).writerows(rows)

    def test_quoted_reordered_and_read_only(self):
        self.save(self.rows[:1] + self.rows[1:][::-1])
        before = self.path.read_bytes()
        check(self.path)
        self.assertEqual(self.path.read_bytes(), before)

    def test_points_to_wrong_cell(self):
        for number, index, value, address in [
            (1, 1, 22, "B2"), (2, 2, "", "C3"), (3, 3, 31, "D4"),
            (4, 1, 7694, "B5"), (4, 3, "=SUM(D2:D4)", "D5"),
        ]:
            with self.subTest(address=address):
                rows = [r.copy() for r in self.rows]
                rows[number][index] = value
                self.save(rows)
                with self.assertRaisesRegex(ValueError, "^" + address + " "):
                    check(self.path)

    def test_wrong_shape_and_duplicate_group(self):
        for rows in ([], self.rows[:-1], self.rows + [[]],
                     self.rows[:-1] + [self.rows[1]], self.rows[:-1] + [self.rows[-1][:-1]]):
            with self.subTest(rows=rows):
                self.save(rows)
                with self.assertRaises(ValueError):
                    check(self.path)
        self.save(self.rows, ";")
        with self.assertRaisesRegex(ValueError, "запятая"):
            check(self.path)
