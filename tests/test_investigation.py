"""Регрессии по материалам расследования, без сети и браузерных зависимостей."""
import html
import json
import re
import unittest
from zipfile import ZipFile

from environment.virtualbox.portal import build
from tools.analysis.ait_activity import BASE
from tools.analysis.ait_http import DEFAULT_ARCHIVE
from tools.analysis.check_timeline import AUDIT, AUTH, TEMPLATE, WEB, expected_times


class InvestigationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lesson = (build.LESSONS / "06.html").read_text(encoding="utf-8")
        cls.script = (build.HERE / "investigation.js").read_text(encoding="utf-8")

    def test_xubuntu_guide(self):
        guide = (TEMPLATE.parent.parent / "virtualbox/README.md").read_text(encoding="utf-8")
        commands = [html.unescape(cmd).strip() for cmd in re.findall(
            r'<code class="language-bash">(.*?)</code>', self.lesson, re.S)]
        self.assertTrue(commands)
        fence = chr(96) * 3
        self.assertEqual(commands, [s.strip() for s in re.findall(
            fence + r"bash\n(.*?)\n" + fence, guide, re.S)])
        self.assertEqual(build.IMAGE.findall(self.lesson),
                         re.findall(r"\]\(\.\./images/([a-z0-9-]+\.svg)\)", guide))
        self.assertNotIn("§", guide)

    def test_assistance_at_each_stage(self):
        steps = re.findall(r'<section id="step\d">(.*?)</section>', self.lesson, re.S)
        self.assertEqual(len(steps), 8)
        for i, step in enumerate(steps, 1):
            with self.subTest(step=i):
                self.assertEqual(step.count('class="iv-coach"'), 1)
                self.assertEqual(re.findall(r"<summary>([1-4]) · ", step), list("1234"))
                self.assertIn(f'data-iv-finish="{i}"', step)
                if i < 7:
                    self.assertNotIn("--labels", step)
                    self.assertNotIn("marked=", step)
        self.assertIn('data-iv-note="prior"', steps[5])
        self.assertIn("data-iv-labels hidden", steps[6])
        self.assertIn("--labels", steps[6])
        self.assertIn("data-iv-conclusion", steps[7])
        self.assertNotIn("/* INVESTIGATION */", build.render("06"))

    def test_timeline_matches_original_records(self):
        # Встроены только выбранные поля. Проверяем время и происхождение фрагментов.
        sources = {"Apache": WEB, "Auth": AUTH, "Audit": AUDIT}
        records = json.loads(re.search(
            r"const cards = (\[.*?\n  \]);", self.script, re.S)[1])
        times = expected_times()
        self.assertEqual(len(records), 7)
        self.assertEqual({int(c["line"]) for c in records}, {8529, 8530, 145, 149, 150, 1863, 1864})
        with ZipFile(DEFAULT_ARCHIVE) as archive:
            files = {path: archive.read("AIT-v2.0/gather/" + BASE + path).decode().splitlines()
                     for path in sources.values()}
        for c in records:
            with self.subTest(line=c["line"]):
                name, index = sources[c["src"]], int(c["line"])
                self.assertIn(name, self.script)
                self.assertEqual(times[name, index], "2022-01-24T" + c["time"] + "+00:00")
                line = files[name][index-1]
                pos = 0
                for piece in c["raw"].split("…"):
                    piece = piece.strip()
                    if piece:
                        pos = line.index(piece, pos) + len(piece)
                for key in ("ip", "pid", "acct", "tty"):
                    if key in c:
                        # Для успешного su терминал уточняется только в сообщении 146.
                        target = files[AUTH][145] if index == 145 and key == "tty" else line
                        self.assertIn(c[key], target)
        self.assertIn('exe="/usr/bin/sudo"', files[AUDIT][1864])
        self.assertIn('pid=27966', files[AUDIT][1864])
