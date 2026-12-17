from __future__ import annotations
from pathlib import Path
import tempfile
import unittest

from ai_re_lab.exposure import analyze_artifact
from ai_re_lab.util import ROOT


class ExposureTests(unittest.TestCase):
    def test_ascii_utf16_names_and_paths(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as directory:
            artifact = Path(directory) / "sample.bin"
            artifact.write_bytes(b"printable\x00gcd_u32\x00D:\\project\\sample.c\x00" + "wide_text".encode("utf-16le"))
            result = analyze_artifact(artifact, ["gcd_u32", "missing_name"], lambda value: value.replace("D:\\project", "<PROJECT>"))
        self.assertGreaterEqual(result["ascii_string_candidates"], 2)
        self.assertGreaterEqual(result["utf16le_string_candidates"], 1)
        self.assertEqual(result["meaningful_known_function_names"], ["gcd_u32"])
        self.assertTrue(any("<PROJECT>" in item for item in result["source_path_candidates"]))


if __name__ == "__main__":
    unittest.main()
