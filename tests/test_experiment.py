"""Проверки на границах интервалов и на фиксированной выборке SSH32."""

import csv
import tempfile
import unittest
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

from tools.analysis.experiment import INDICATORS, SOURCE, RULES, match_labels, metrics, score
from tools.parsing.ssh_events import STAMP, detect, group, peak

BASE = datetime(2026, 11, 24, 23, 58)


def event(seconds, host="lab", user="student", ip="192.0.2.10", status="Failed"):
    stamp = (BASE + timedelta(seconds=seconds)).strftime(STAMP)
    return f"{stamp} {host} sshd[51]: {status} password for {user} from {ip} port 4321 ssh2"


class ParsingAndWindows(unittest.TestCase):
    def test_inclusive_left_boundary_across_midnight(self):
        for last, expected in ((300, 5), (301, 4)):
            with self.subTest(last=last):
                episode, = group(event(t) for t in (0, 60, 120, 180, last))
                self.assertEqual(peak(episode.failures, 300), expected)

    def test_rolling_window_finds_later_cluster_and_equal_times(self):
        episode, = group(event(t) for t in (0, 390, 390, 391, 392, 393))
        self.assertEqual(peak(episode.failures, 60), 5)

    def test_idle_limit_only_after_600_seconds(self):
        a, b = group([event(0), event(600, status="Accepted"), event(1201)])
        self.assertEqual(a.lines, [1, 2])
        self.assertEqual(b.lines, [3])
        self.assertEqual(len(a.failures), 1)

    def test_interleaved_keys_do_not_merge(self):
        result = group([event(0), event(1, host="other"), event(2, user="admin"),
                        event(3, ip="192.0.2.20"), event(4)])
        self.assertEqual([r.lines for r in result], [[1, 5], [2], [3], [4]])

    def test_bad_input_is_not_silently_counted_as_normal(self):
        for lines in ([], ["unknown"], [event(1), event(0)], [event(0, ip="192.0.2.300")]):
            with self.subTest(lines=lines), self.assertRaises(ValueError):
                group(lines)

    def test_exact_address_and_no_labels_required(self):
        with tempfile.TemporaryDirectory() as temp:
            log, indicators = Path(temp) / "log", Path(temp) / "ioc.csv"
            log.write_text(event(0, status="Accepted"), encoding="utf-8")
            indicators.write_text("ip\n192.0.2.1\n", encoding="utf-8-sig")
            row, = detect(log, indicators)
            self.assertEqual((row["ioc"], row["peak_300s"], row["accepted"]), (0, 0, 1))
            self.assertNotIn("review", row)
            indicators.write_text("ip\n192.0.2.10\n", encoding="utf-8")
            self.assertEqual(detect(log, indicators)[0]["ioc"], 1)


class Experiment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.predictions = detect(SOURCE / "events.log", INDICATORS)
        with (SOURCE / "labels.csv").open(encoding="utf-8", newline="") as src:
            cls.labels = list(csv.DictReader(src))

    def test_every_event_belongs_to_one_episode(self):
        self.assertEqual(len(self.predictions), 32)
        numbers = sorted(int(n) for row in self.predictions for n in row["lines"].split())
        self.assertEqual(numbers, list(range(1, 138)))

    def test_control_covers_all_features_and_both_labels(self):
        verdicts = match_labels(self.predictions, reversed(self.labels))
        actual = {(p["ioc"], p["burst"], v["review"])
                  for p, v in zip(self.predictions, verdicts) if v["split"] == "control"}
        self.assertEqual(actual, {(i, b, y) for i in (0, 1) for b in (0, 1) for y in (0, 1)})
        for key in ("host", "ip"):
            left = {r[key] for r in self.predictions[:8]}
            right = {r[key] for r in self.predictions[8:]}
            self.assertTrue(left.isdisjoint(right))

    def test_missing_duplicate_or_misaligned_labels_stop_scoring(self):
        wrong = dict(self.labels[0], lines="999")
        for labels in (self.labels[1:], self.labels + [self.labels[0]], [wrong] + self.labels[1:]):
            with self.assertRaises(ValueError):
                match_labels(self.predictions, labels)

    def test_four_rules_follow_truth_table(self):
        for p in self.predictions:
            self.assertEqual(p["either"], int(p["ioc"] or p["burst"]))
            self.assertEqual(p["both"], int(p["ioc"] and p["burst"]))

    def test_controls_excluded_from_all_metrics(self):
        verdicts, rows, windows = score(self.predictions)
        self.assertEqual(Counter(v["review"] for v in verdicts if v["split"] == "test"),
                         {0: 12, 1: 12})
        self.assertEqual(tuple(r["rule"] for r in rows), RULES)
        self.assertEqual([tuple(r[k] for k in ("TP", "FP", "FN", "TN")) for r in rows],
                         [(6, 3, 6, 9), (8, 3, 4, 9), (10, 5, 2, 7), (4, 1, 8, 11)])
        for r in rows + windows:
            self.assertEqual(sum(r[k] for k in ("TP", "FP", "FN", "TN")), 24)
        self.assertEqual([r["TP"] for r in windows], [3, 4, 8])

    def test_zero_denominator_is_explicit(self):
        result = metrics([{"r": "TN"}], "r")
        self.assertEqual((result["precision"], result["recall"], result["f1"]),
                         ("NA", "NA", "NA"))


if __name__ == "__main__":
    unittest.main()
