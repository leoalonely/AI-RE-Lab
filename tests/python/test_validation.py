from __future__ import annotations
import copy
import json
from pathlib import Path
import unittest

from ai_re_lab.util import ROOT, load_json
from ai_re_lab.validation import validate_assessments, validate_response


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.response = load_json(ROOT / "fixtures/responses/math_correct.json")

    def test_correct_fixture_validates(self):
        self.assertEqual(validate_response(self.response)["schema_version"], "1.0")

    def test_wrong_assessment_fixture_validates(self):
        data = load_json(ROOT / "fixtures/assessments/math_wrong.json")
        self.assertEqual(len(validate_assessments(data)["function_assessments"]), 5)

    def test_negative_cost_rejected(self):
        data = copy.deepcopy(self.response)
        data["analysis_cost"]["rounds"] = -1
        with self.assertRaisesRegex(ValueError, "non-negative"):
            validate_response(data)

    def test_duplicate_function_rejected(self):
        data = copy.deepcopy(self.response)
        data["functions"][1]["function_id"] = data["functions"][0]["function_id"]
        with self.assertRaisesRegex(ValueError, "duplicate"):
            validate_response(data)

    def test_invalid_assessment_rejected(self):
        data = load_json(ROOT / "fixtures/assessments/math_correct.json")
        data["function_assessments"][0]["assessment"] = "mostly"
        with self.assertRaisesRegex(ValueError, "invalid assessment"):
            validate_assessments(data)

    def test_source_rewrite_requires_source(self):
        data = copy.deepcopy(self.response)
        data["rewrite"] = {"kind": "source", "sample": "math"}
        with self.assertRaisesRegex(ValueError, "never executed"):
            validate_response(data)


if __name__ == "__main__":
    unittest.main()
