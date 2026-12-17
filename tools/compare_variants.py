"""Compare A/B/C observable behavior under identical public cases."""
from __future__ import annotations
import argparse
from pathlib import Path
from run_behavior_tests import load_suite, run_suite

TARGETS = {"math": "math_algorithms.exe", "parser": "text_parser.exe", "fsm": "state_machine.exe"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--build-root", default="build")
    parser.add_argument("--config", default="Release")
    args = parser.parse_args()
    root = Path(args.build_root)
    failed = False
    for sample, target in TARGETS.items():
        suite = load_suite(Path("tests") / "suites" / "public" / f"{sample}.json")
        baseline = None
        for variant in "ABC":
            result = run_suite(root / variant / args.config / target, suite)
            if not result["all_passed"]:
                print(f"FAIL {variant}/{sample}: {result['passed']}/{result['total']} passed")
                failed = True
            observable = [(case["expected"], case["actual"]) for case in result["cases"]]
            if baseline is None:
                baseline = observable
            elif observable != baseline:
                print(f"FAIL {variant}/{sample}: observable behavior differs from A")
                failed = True
        if not failed:
            print(f"PASS A/B/C {sample}: identical behavior on {len(suite['cases'])} cases")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
