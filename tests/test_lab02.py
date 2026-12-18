"""Проверка бланка второй работы на данных учебного журнала."""

import csv
import tempfile
import unittest
from pathlib import Path

from tools.analysis.check_series import TEMPLATE, check


class SeriesReportTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.report = Path(tmp.name) / "series.csv"
        with TEMPLATE.open(encoding="utf-8-sig", newline="") as src:
            header = next(csv.reader(src))
        self.rows = [
            header,
            ["192.0.2.10", "09:00:10", "09:00:22", "1", "1", "0", "0", "1 2"],
            ["1.1.220.166", "09:10:00", "09:11:40", "5", "0", "1", "1", "3 4 5 6 7"],
            ["198.51.100.20", "09:20:00", "09:21:40", "5", "0", "1", "0", "8 9 10 11 12"],
        ]

    def save(self, rows, sep=","):
        with self.report.open("w", encoding="utf-8-sig", newline="") as dst:
            csv.writer(dst, delimiter=sep, quoting=csv.QUOTE_ALL).writerows(rows)

    def test_order_and_read_only(self):
        self.save(self.rows[:1] + self.rows[1:][::-1])
        before = self.report.read_bytes()
        check(self.report)
        self.assertEqual(self.report.read_bytes(), before)

    def test_points_to_wrong_cell(self):
        for col, value in enumerate(["1.1.220.16", "9:10:00", "09:12:00", "4", "1", "0", "0", "3 4"]):
            with self.subTest(col=col):
                rows = [row.copy() for row in self.rows]
                rows[2][col] = value
                self.save(rows)
                with self.assertRaisesRegex(ValueError, f"^{'ABCDEFGH'[col]}3 "):
                    check(self.report)

    def test_empty_missing_extra_or_duplicate(self):
        for rows in ([], self.rows[:1], self.rows[:-1], self.rows + [[]],
                     self.rows[:-1] + [self.rows[1]], self.rows[:-1] + [self.rows[-1][:-1]]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                self.save(rows)
                check(self.report)

    def test_wrong_separator(self):
        self.save(self.rows, ";")
        with self.assertRaisesRegex(ValueError, "запятая"):
            check(self.report)
