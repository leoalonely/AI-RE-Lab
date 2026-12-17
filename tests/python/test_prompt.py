from __future__ import annotations
import json
from pathlib import Path
import tempfile
import unittest

from ai_re_lab.exporting import generate_prompt
from ai_re_lab.reporting import render_report
from ai_re_lab.util import ROOT, write_json


class PromptTests(unittest.TestCase):
    def test_prompt_uses_ids_without_ground_truth(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as directory:
            base = Path(directory)
            (base / "math").mkdir()
            write_json(base / "math/strings.json", {"string_samples": [{"text": "42"}]})
            (base / "math/symbols.txt").write_text("symbol evidence", encoding="utf-8")
            (base / "math/disassembly.txt").write_text("mov eax, 1", encoding="utf-8")
            package = {"schema_version":"1.0","experiment_id":"unit-test","variant":"B","decompiler":{"status":"not_run"},"samples":[{"sample":"math","functions":[{"function_id":"math.f1"}],"materials":{"strings":"math/strings.json","symbols":"math/symbols.txt","disassembly":"math/disassembly.txt"}}]}
            write_json(base / "analysis-package.json", package)
            generate_prompt(base / "analysis-package.json", base / "prompt.md", "function_analysis", 1000)
            prompt = (base / "prompt.md").read_text(encoding="utf-8")
        self.assertIn("math.f1", prompt)
        self.assertNotIn("clamp_i32", prompt)
        self.assertNotIn("Ground-truth purposes", prompt)


if __name__ == "__main__":
    unittest.main()
