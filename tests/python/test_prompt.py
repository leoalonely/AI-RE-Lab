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

    def test_address_anchored_prompt_is_complete_and_explicit(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as directory:
            base = Path(directory)
            (base / "math/functions").mkdir(parents=True)
            write_json(base / "math/strings.json", {"string_samples": [{"text": "42"}]})
            (base / "math/symbols.txt").write_text("symbol evidence", encoding="utf-8")
            body = "mov eax, 1\n" + ("nop\n" * 50)
            (base / "math/functions/math_f1.asm").write_text(body, encoding="utf-8")
            package = {"schema_version":"1.0","experiment_id":"unit-test-anchored","variant":"A","decompiler":{"status":"not_run"},"samples":[{"sample":"math","functions":[{"function_id":"math.f1","entry_address":"0x140001000","disassembly_status":"completed","materials":{"disassembly":"math/functions/math_f1.asm"}}],"materials":{"strings":"math/strings.json","symbols":"math/symbols.txt","disassembly":"math/disassembly.txt"}}]}
            write_json(base / "analysis-package.json", package)
            generate_prompt(base / "analysis-package.json", base / "prompt.md", "function_analysis", 0)
            prompt = (base / "prompt.md").read_text(encoding="utf-8")
            prompt_json = json.loads((base / "prompt.json").read_text(encoding="utf-8"))
        self.assertIn("Entry address: 0x140001000", prompt)
        self.assertIn("complete extracted function body", prompt)
        self.assertIn(body, prompt)
        self.assertIn('"function_id": "math.f1"', prompt)
        self.assertIn('"predicted_purpose": "REPLACE WITH YOUR ANALYSIS"', prompt)
        self.assertEqual(prompt_json["expected_function_ids"], ["math.f1"])
        self.assertNotIn("clamp_i32", prompt)

    def test_linker_map_anchors_functions_without_source_names(self):
        from ai_re_lab.exporting import export_function_disassembly

        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as directory:
            base = Path(directory)
            (base / "math.map").write_text(
                "  0001:00000000       clamp_i32                0000000140001000     math.obj\n"
                "  0001:00000010       gcd_u32                  0000000140001010     math.obj\n"
                "  0001:00000020       main                     0000000140001020     math.obj\n",
                encoding="utf-8",
            )
            (base / "disassembly.txt").write_text(
                "clamp_i32:\n"
                "  0000000140001000: E8 0B 00 00 00  call        gcd_u32\n"
                "                    00\n"
                "gcd_u32:\n"
                "  0000000140001010: C3                 ret\n"
                "main:\n"
                "  0000000140001020: C3                 ret\n",
                encoding="utf-8",
            )
            functions = [
                {"function_id":"math.f1","source_name":"clamp_i32"},
                {"function_id":"math.f2","source_name":"gcd_u32"},
            ]
            entries = export_function_disassembly("math", functions, base / "math.map", base / "disassembly.txt", base)
            first = (base / entries[0]["materials"]["disassembly"]).read_text(encoding="utf-8")
            second = (base / entries[1]["materials"]["disassembly"]).read_text(encoding="utf-8")
        self.assertEqual(entries[0]["entry_address"], "0x140001000")
        self.assertIn("math.f2", first)
        self.assertNotIn("clamp_i32", first)
        self.assertNotIn("gcd_u32", first)
        self.assertIn("140001010", second)
        self.assertNotIn("140001020", second)


if __name__ == "__main__":
    unittest.main()
