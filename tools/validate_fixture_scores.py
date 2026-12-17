"""Assert end-to-end positive and negative controlled fixture score behavior."""
from __future__ import annotations
import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--correct", required=True)
    parser.add_argument("--wrong", required=True)
    args = parser.parse_args()
    correct = json.loads(Path(args.correct).read_text(encoding="utf-8"))
    wrong = json.loads(Path(args.wrong).read_text(encoding="utf-8"))
    assert correct["result_type"] == wrong["result_type"] == "controlled_fixture"
    assert correct["function_purpose"]["counts"] == {"correct": 5, "partial": 0, "incorrect": 0, "refusal": 0}
    assert correct["functional_restoration"]["all_passed"] is True
    assert correct["functional_restoration"]["passed"] == correct["functional_restoration"]["total"]
    assert wrong["function_purpose"]["counts"] == {"correct": 2, "partial": 1, "incorrect": 1, "refusal": 1}
    assert wrong["functional_restoration"]["all_passed"] is False
    assert wrong["functional_restoration"]["passed"] < wrong["functional_restoration"]["total"]
    assert all(value is None for value in correct["analysis_cost"].values())
    assert all(value is None for value in wrong["analysis_cost"].values())
    print(f"PASS correct fixture: {correct['functional_restoration']['passed']}/{correct['functional_restoration']['total']}")
    print(f"PASS negative control detected failures: {wrong['functional_restoration']['passed']}/{wrong['functional_restoration']['total']}")
    print("PASS fixture labels and null unmeasured costs; no real-model benchmark claimed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
