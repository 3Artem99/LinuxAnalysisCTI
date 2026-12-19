"""Согласованность материалов Xubuntu и проверка данных учебного сравнения."""
import html
import re
import unittest
from ipaddress import IPv4Address
from pathlib import Path

from environment.virtualbox.portal import build
from research.sources import compare


ROOT = Path(__file__).resolve().parents[1]


class ExerciseTest(unittest.TestCase):
    def test_commands_in_both_guides(self):
        for number, exercise in enumerate(("ssh", "sources", "http", "audit"), 2):
            with self.subTest(lab=number):
                lesson = (build.LESSONS / f"{number:02}.html").read_text(encoding="utf-8")
                guide, = (ROOT / "labs").glob(f"{number:02}-*/virtualbox/README.md")
                markdown = guide.read_text(encoding="utf-8")
                blocks = re.findall(r'<code class="language-bash">(.*?)</code>', lesson, re.S)
                self.assertTrue(blocks)
                self.assertEqual([html.unescape(cmd).strip() for cmd in blocks],
                                 [cmd.strip() for cmd in re.findall(
                                     r"```bash\n(.*?)\n```", markdown, re.S)])
                self.assertEqual(lesson.count(f'data-exercise="{exercise}"'), 1)
                self.assertNotIn("/* PRACTICE */", build.render(f"{number:02}"))
                self.assertNotIn("§", markdown)

    def test_source_data_matches_both_excerpts_and_python_example(self):
        lesson = (build.LESSONS / "03.html").read_text(encoding="utf-8")
        examples = [html.unescape(s).strip() for s in re.findall(
            r'<pre class="tree">(.*?)</pre>', lesson, re.S)]
        commands = [html.unescape(s) for s in re.findall(
            r'<code class="language-bash">(.*?)</code>', lesson, re.S)]
        python, = [s for s in commands if s.startswith("python3 - <<'PY'")]
        for name in ("training-a.csv", "training-b.json"):
            source = (compare.HERE / name).read_text(encoding="utf-8").strip()
            self.assertIn(source, examples)
            self.assertIn(source, python)

    def test_publication_times_and_normalization(self):
        a, b = compare.training("2026-01-24T09:00:00Z").values()
        self.assertEqual(a, ({IPv4Address("192.0.2.10"), IPv4Address("192.0.2.20")},
                             ["192.0.2.999"], 1))
        self.assertIsNone(b)
        # 12:10 в Москве совпадает с 09:10 UTC, когда поступает B.
        late = compare.training("2026-01-24T12:10:00+03:00")
        self.assertEqual(late["A"], a)
        x, y = a[0], late["B"][0]
        self.assertEqual(x & y, {IPv4Address("192.0.2.20")})
        self.assertEqual(y - x, {IPv4Address("192.0.2.30")})
        self.assertEqual(len(x | y), 3)
        with self.assertRaises(ValueError):
            compare.training("2026-01-24T09:10:00")

    def test_ssh32_feed_and_documentation_addresses(self):
        self.assertEqual(compare.availability(), (24, 9, 15))
