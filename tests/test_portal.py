"""Автономная сборка для учебной Xubuntu."""

import base64
import tempfile
import unittest
from pathlib import Path

from environment.virtualbox.portal import build


class PortalTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = build.build().decode("utf-8")

    def test_six_lessons_and_navigation(self):
        self.assertTrue(self.page.startswith(build.MARKER))
        self.assertEqual(self.page.count('<template id="lesson-'), 7)
        self.assertEqual(self.page.count('class="tile '), 6)
        self.assertIn('href="#lab07" id="bonus"', self.page)
        for number in build.NUMBERS:
            with self.subTest(lab=number):
                self.assertIn(f'href="#lab{number}" class="tile ', self.page)
                start = self.page.index(f'<template id="lesson-{number}">')
                lesson = self.page[start:self.page.index('</template>', start)]
                self.assertIn(f"Лабораторная работа {number}", lesson)
                self.assertIn('id="answer"', lesson)
                self.assertIn('id="viewer"', lesson)
                for step in range(1, 9):
                    self.assertEqual(lesson.count(f'href="#step{step}"'), 1)
                    self.assertEqual(lesson.count(f'id="step{step}"'), 1)

    def test_offline_assets(self):
        self.assertNotRegex(self.page, r'<(?:script|img|iframe)\b[^>]*\bsrc="(?!data:)')
        self.assertNotRegex(self.page, r'<link [^>]*href="(?!data:)|@import\s|url\(https?:')
        images = [base64.b64decode(m[1], validate=True) for m in build.EMBEDDED.finditer(self.page)]
        originals = []
        for number in build.NUMBERS:
            lesson = (build.LESSONS / f"{number}.html").read_text(encoding="utf-8")
            directory = build.image_dir(number)
            originals.extend(build.svg(directory / name) for name in build.IMAGE.findall(lesson))
        self.assertEqual(len(originals), 42)
        bonus = (build.LESSONS / "07.html").read_text(encoding="utf-8")
        originals.extend(build.svg(build.image_dir("07") / name) for name in build.IMAGE.findall(bonus))
        self.assertEqual(images, originals)

    def test_research_screenshots(self):
        lesson = (build.LESSONS / "07.html").read_text(encoding="utf-8")
        directory = build.image_dir("07")
        guide = (directory.parent / "virtualbox" / "README.md").read_text(encoding="utf-8")
        standalone = build.research_guide().decode("utf-8")
        self.assertIn("ssh32-check.svg", build.IMAGE.findall(lesson))
        for name in build.IMAGE.findall(lesson):
            self.assertIn(f"](../images/{name})", guide)
            self.assertIn(build.data_uri(build.svg(directory / name)), standalone)
        self.assertNotIn('src="images/', standalone)
        self.assertIn('id="viewer"', standalone)
        self.assertIn("mountViewer(document)", standalone)

    def test_rebuild_preserves_unrelated_files(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "Workspace" / "LinuxAnalysisCTI.html"
            build.write(path, build.MARKER.encode())
            build.write(path, self.page.encode())
            self.assertEqual(path.read_bytes(), self.page.encode())
            path.write_bytes(b"other document")
            with self.assertRaises(ValueError):
                build.write(path, self.page.encode())
            self.assertEqual(path.read_bytes(), b"other document")

    def test_reject_incomplete_or_active_lessons(self):
        lesson = (build.LESSONS / "01.html").read_text(encoding="utf-8")
        for bad in (lesson.replace('id="step6"', 'id="step7"'), lesson + "<script></script>"):
            with self.assertRaises(ValueError):
                build.validate(bad, "01")
