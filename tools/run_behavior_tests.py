"""Run declarative public or private behavior suites against a known executable."""
from __future__ import annotations
import argparse
import json
import subprocess
from pathlib import Path
from typing import Any


def load_suite(path: str | Path) -> dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("schema_version") != "1.0" or not isinstance(data.get("cases"), list):
        raise ValueError("invalid behavior suite")
    for case in data["cases"]:
        if not isinstance(case.get("name"), str) or not isinstance(case.get("args"), list):
            raise ValueError("each case needs a name and argument list")
    return data


def run_suite(executable: str | Path, suite: dict[str, Any], timeout: float = 10.0) -> dict[str, Any]:
    results = []
    for case in suite["cases"]:
        completed = subprocess.run(
            [str(executable), *case["args"]],
            input=case.get("stdin", ""),
            text=True,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
        expected = {
            "returncode": case.get("returncode", 0),
            "stdout": case.get("stdout", ""),
            "stderr": case.get("stderr", ""),
        }
        actual = {"returncode": completed.returncode, "stdout": completed.stdout, "stderr": completed.stderr}
        passed = actual == expected
        results.append({"name": case["name"], "args": case["args"], "passed": passed, "expected": expected, "actual": actual})
    passed_count = sum(item["passed"] for item in results)
    return {
        "sample": suite["sample"],
        "scope": suite.get("scope", "public"),
        "total": len(results),
        "passed": passed_count,
        "pass_rate": passed_count / len(results) if results else None,
        "all_passed": passed_count == len(results),
        "cases": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--exe", required=True)
    parser.add_argument("--suite", required=True)
    parser.add_argument("--sample")
    parser.add_argument("--output")
    args = parser.parse_args()
    suite = load_suite(args.suite)
    if args.sample and suite.get("sample") != args.sample:
        raise SystemExit("suite sample does not match --sample")
    result = run_suite(args.exe, suite)
    for case in result["cases"]:
        print(f"{'PASS' if case['passed'] else 'FAIL'} {case['name']}")
        if not case["passed"]:
            print(json.dumps(case, ensure_ascii=False, indent=2))
    print(f"{result['passed']}/{result['total']} behavior cases passed")
    if args.output:
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0 if result["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
