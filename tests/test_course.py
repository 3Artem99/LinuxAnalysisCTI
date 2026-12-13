"""Сверка файлов курса и контрольных значений для самостоятельной работы."""

import csv
import hashlib
import unittest
from pathlib import Path

from tools.analysis.ait_activity import timeline
from tools.analysis.ait_http import DEFAULT_ARCHIVE, NAME, from_zip
from tools.analysis.loghub import analyze

DATA = Path(__file__).resolve().parents[1] / "datasets"


class CourseDataTest(unittest.TestCase):
    def test_manifest_and_checksums(self):
        with (DATA / "manifest.csv").open(encoding="utf-8-sig", newline="") as src:
            records = list(csv.DictReader(src))
        checks = (DATA / "checksums.sha256").read_text(encoding="utf-8").splitlines()
        by_name = {}
        for line in checks:
            digest, name = line.split("  ", 1)
            self.assertNotIn(name, by_name)
            by_name[name] = digest
        self.assertEqual(len(records), len(by_name))
        self.assertEqual({row["path"] for row in records}, set(by_name))
        for row in records:
            name = row["path"]
            with self.subTest(path=name):
                path = (DATA / name).resolve()
                self.assertIn(DATA, path.parents)
                self.assertEqual(path.stat().st_size, int(row["bytes"]))
                self.assertEqual(row["sha256"], by_name[name])
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), by_name[name])

    def test_loghub_ssh(self):
        self.assertEqual(analyze("SSH"), {
            "rows": 655147, "direct": 160620, "summaries": 36967, "repeats": 184011,
        })

    def test_loghub_apache(self):
        self.assertEqual(analyze("Apache"), {
            "rows": 56482, "errors": 38081, "missing": 20861,
        })

    def test_ait_http_sample(self):
        counts = from_zip(DEFAULT_ARCHIVE)
        self.assertEqual(sum(counts.values()), 8530)
        self.assertEqual(counts[404, False], 22)
        self.assertEqual(counts[404, True], 7619)
        self.assertEqual(counts[200, True] + counts["other", True], 76)

    def test_ait_line_numbers(self):
        blind = list(timeline(DEFAULT_ARCHIVE))
        tagged = list(timeline(DEFAULT_ARCHIVE, include_labels=True))
        self.assertEqual(len(tagged), 20)
        self.assertEqual([row[:3] for row in blind], [row[:3] for row in tagged])
        self.assertTrue(all(row[3] is None for row in blind))
        self.assertEqual([(i, label) for name, i, _, label in tagged if name == NAME],
                         [(8528, True), (8529, True), (8530, False)])
        self.assertEqual([i for name, i, _, _ in tagged if name.endswith("/audit.log")],
                         list(range(1860, 1869)))
