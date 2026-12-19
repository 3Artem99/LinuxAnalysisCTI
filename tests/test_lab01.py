"""Первая работа. Общие команды двух версий и проверка студенческого CSV."""

import csv
import html
import importlib.util
import re
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs" / "01-linux-logging"
SPEC = importlib.util.spec_from_file_location("check_observation", LAB / "check_observation.py")
checker = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(checker)


class FirstLessonTest(unittest.TestCase):
    def test_xubuntu_commands_agree(self):
        portal = ROOT / "environment/virtualbox/portal/lessons/01.html"
        page = portal.read_text(encoding="utf-8")
        guide = (LAB / "virtualbox/README.md").read_text(encoding="utf-8")
        commands = [html.unescape(s).strip() for s in re.findall(
            r'<code class="language-bash">(.*?)</code>', page, re.S)]
        self.assertTrue(commands)
        self.assertEqual(commands, [s.strip() for s in re.findall(r"```bash\n(.*?)\n```", guide, re.S)])

    def test_observation(self):
        header = checker.read_csv(checker.TEMPLATE)[0]
        fields = ["cti-lab", "logger", "721", "course-start", "_COMM"]
        msk = ["journalctl-msk", "cti-test", "2026-01-24T01:15:00+03:00", *fields]
        utc = ["journalctl-utc", "cti-test", "2026-01-23T22:15:00+00:00", *fields]
        # При переносе через полночь меняется и дата. Лишнее поле моделирует
        # ошибку при автоматическом выборе разделителей в Calc.
        examples = [
            (utc, None),
            (utc[:2] + ["2026-01-24T22:15:00+00:00", *fields], "разные моменты"),
            (utc[:2] + ["2026-01-23T22:15:00", *fields], "C3"),
            (utc[:5] + ["722", *utc[6:]], "F2 и F3"),
            (utc[:2] + ["2026-01-23T22", "15:00+00:00", *fields], "Tab"),
        ]
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "observation.csv"
            for row, error in examples:
                with self.subTest(error=error):
                    with path.open("w", encoding="utf-8", newline="") as stream:
                        csv.writer(stream).writerows([header, msk, row])
                    if error is None:
                        checker.check(path)
                    else:
                        with self.assertRaisesRegex(ValueError, error):
                            checker.check(path)
