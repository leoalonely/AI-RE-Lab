from __future__ import annotations
import unittest

from ai_re_lab.scoring import catalog_index, functional_for_response
from ai_re_lab.util import ROOT
from tools.run_behavior_tests import load_suite


class BehaviorAndSafetyTests(unittest.TestCase):
    def test_public_suites_cover_success_boundary_and_error(self):
        expected = {"math": 19, "parser": 18, "fsm": 17}
        for sample, count in expected.items():
            suite = load_suite(ROOT / "tests/suites/public" / f"{sample}.json")
            self.assertEqual(len(suite["cases"]), count)
            self.assertTrue(any(case.get("returncode", 0) != 0 for case in suite["cases"]))

    def test_catalog_ids_are_unique(self):
        index = catalog_index()
        self.assertEqual(len(index), 14)

    def test_source_rewrite_is_not_executed_on_host(self):
        response = {"rewrite": {"kind": "source", "sample": "math", "source": "int main(void){return 99;}"}}
        result = functional_for_response(response, ROOT / "build", "Release", None, None)
        self.assertEqual(result["status"], "not_run")
        self.assertIn("never executed", result["reason"])


if __name__ == "__main__":
    unittest.main()
