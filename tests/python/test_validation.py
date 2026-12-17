from __future__ import annotations
import copy
import json
from pathlib import Path
import unittest

from ai_re_lab.util import ROOT, load_json
from ai_re_lab.validation import validate_assessments, validate_response, validate_response_coverage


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

    def test_real_response_requires_exact_function_coverage(self):
        data = copy.deepcopy(self.response)
        data["experiment_id"] = "real-unit-test"
        data["model"]["is_fixture"] = False
        data["functions"] = [
            {"function_id":"math.f1","predicted_purpose":"one"},
            {"function_id":"math.f2","predicted_purpose":"two"},
        ]
        package = {"experiment_id":"real-unit-test","samples":[{"sample":"math","functions":[{"function_id":"math.f1"},{"function_id":"math.f2"}]}]}
        self.assertEqual(validate_response_coverage(data, package)["experiment_id"], "real-unit-test")
        with self.assertRaisesRegex(ValueError, "missing=\\['math.f2'\\]"):
            validate_response_coverage({**data, "functions": data["functions"][:1]}, package)
        extra = data["functions"] + [{"function_id":"fsm.f1","predicted_purpose":"extra"}]
        with self.assertRaisesRegex(ValueError, "unexpected=\\['fsm.f1'\\]"):
            validate_response_coverage({**data, "functions": extra}, package)

    def test_coverage_rejects_mismatched_experiment(self):
        with self.assertRaisesRegex(ValueError, "experiment_id differ"):
            validate_response_coverage({"experiment_id":"one","functions":[]}, {"experiment_id":"two","samples":[]})


if __name__ == "__main__":
    unittest.main()
