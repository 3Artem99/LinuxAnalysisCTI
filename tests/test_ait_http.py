import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from tools.analysis.ait_http import NAME, compare, from_zip

ROWS = [
    b'192.0.2.1 - - [23/Jan/2022:06:36:13 +0000] "GET /a HTTP/1.1" 404 9',
    b'192.0.2.1 - - [23/Jan/2022:06:36:14 +0000] "GET /b HTTP/1.1" 200 404',
    b'192.0.2.1 - - [23/Jan/2022:06:36:15 +0000] "-" 408 0',
]
LABEL = b'{"line":2,"labels":["a","b"]}'


class AitHTTP(unittest.TestCase):
    def test_one_based_lines_and_multiple_labels(self):
        counts = compare(ROWS, [LABEL])
        self.assertEqual(counts, {(404, False): 1, (200, True): 1, ("other", False): 1})

    def test_damaged_pair_fails_loudly(self):
        for rows, labels in ((ROWS, [LABEL, LABEL]), (ROWS[:1], [LABEL]), ([b"?"], [])):
            with self.assertRaises(ValueError):
                compare(rows, labels)

    def test_both_zip_layouts(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "sample.zip"
            for root in ("", "AIT-v2.0/"):
                with ZipFile(path, "w") as archive:
                    archive.writestr(root + "gather/" + NAME, b"\n".join(ROWS))
                    archive.writestr(root + "labels/" + NAME, LABEL)
                self.assertEqual(from_zip(path), compare(ROWS, [LABEL]))
