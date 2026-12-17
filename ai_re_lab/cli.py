from __future__ import annotations
import argparse
import os
from pathlib import Path
import sys

from .exporting import export_materials, generate_prompt
from .reporting import render_report
from .reproduction import reproduce
from .scoring import score_response
from .util import ROOT, find_tool, load_json, run, write_json
from .validation import validate_response, validate_response_coverage


def path(value: str) -> Path:
    candidate = Path(value)
    return candidate if candidate.is_absolute() else ROOT / candidate


def variants(value: str) -> list[str]:
    return list("ABC") if value == "all" else [value]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ai-re-lab", description="Reproducible AI-assisted static reverse-engineering cost measurements")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("configure", "build"):
        p = sub.add_parser(name)
        p.add_argument("--variant", choices=["A", "B", "C", "all"], default="all")
        p.add_argument("--build-root", default="build")
        p.add_argument("--config", default="Release")
        p.add_argument("--generator", help="CMake generator; by default CMake selects the newest installed Visual Studio")
    p = sub.add_parser("test")
    p.add_argument("--build-root", default="build")
    p.add_argument("--config", default="Release")
    p = sub.add_parser("export")
    p.add_argument("--variant", choices=list("ABC"), required=True)
    p.add_argument("--build-root", default="build")
    p.add_argument("--config", default="Release")
    p.add_argument("--output", required=True)
    p = sub.add_parser("prompt")
    p.add_argument("--input", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--template", choices=["function_analysis", "rewrite"], default="function_analysis")
    p.add_argument("--max-chars", type=int, default=0, help="Per-material character limit; 0 keeps complete extracted materials")
    p = sub.add_parser("ingest")
    p.add_argument("--input", required=True)
    p.add_argument("--output", required=True)
    p = sub.add_parser("score")
    p.add_argument("--input", required=True)
    p.add_argument("--assessments", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--build-root", default="build")
    p.add_argument("--config", default="Release")
    p.add_argument("--holdout-dir")
    p.add_argument("--functional-results")
    p.add_argument("--benchmark-repetitions", type=int, default=3)
    p = sub.add_parser("report")
    p.add_argument("--input", action="append", required=True)
    p.add_argument("--output", required=True)
    p = sub.add_parser("reproduce")
    p.add_argument("--output", required=True)
    p.add_argument("--build-root", default="build")
    args = parser.parse_args(argv)

    if args.command == "configure":
        for variant in variants(args.variant):
            arguments = [find_tool("cmake"), "-S", str(ROOT), "-B", str(path(args.build_root) / variant)]
            if args.generator:
                arguments += ["-G", args.generator]
            if not args.generator or "Visual Studio" in args.generator:
                arguments += ["-A", "x64"]
            arguments += [f"-DAI_RE_VARIANT={variant}"]
            run(arguments)
    elif args.command == "build":
        for variant in variants(args.variant):
            run([find_tool("cmake"), "--build", str(path(args.build_root) / variant), "--config", args.config, "--parallel"])
    elif args.command == "test":
        for variant in "ABC":
            run([find_tool("ctest"), "--test-dir", str(path(args.build_root) / variant), "-C", args.config, "--output-on-failure"])
        run([sys.executable, "-m", "unittest", "discover", "-s", "tests/python", "-v"])
        run([sys.executable, "tools/generate_string_catalog.py", "--check"])
        run([sys.executable, "tools/compare_variants.py", "--build-root", args.build_root, "--config", args.config])
        run([sys.executable, "tools/check_string_hiding.py", "--build-root", args.build_root, "--config", args.config])
    elif args.command == "export":
        package = export_materials(args.variant, path(args.build_root), args.config, path(args.output))
        print(f"Exported static materials for {len(package['samples'])} samples; decompiler status: not_run")
    elif args.command == "prompt":
        generate_prompt(path(args.input), path(args.output), args.template, args.max_chars)
        print("Prompt and structured model input generated; no model was called.")
    elif args.command == "ingest":
        response = validate_response(load_json(path(args.input)))
        if not response["model"]["is_fixture"]:
            package = load_json(path(response["analysis_package"]))
            validate_response_coverage(response, package)
        write_json(path(args.output), response)
        print(f"Validated response schema; {len(response['functions'])} function predictions; no code executed.")
    elif args.command == "score":
        if args.benchmark_repetitions < 1:
            parser.error("--benchmark-repetitions must be at least 1")
        holdout = path(args.holdout_dir or os.environ["AI_RE_HOLDOUT_DIR"]) if args.holdout_dir or os.environ.get("AI_RE_HOLDOUT_DIR") else None
        score = score_response(path(args.input), path(args.assessments), path(args.output), path(args.build_root), args.config, holdout, path(args.functional_results) if args.functional_results else None, args.benchmark_repetitions)
        print(f"Score written: {score['result_type']}; function assessments: {score['function_purpose']['counts']}")
    elif args.command == "report":
        scores = [load_json(path(item)) for item in args.input]
        output = path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(render_report(scores), encoding="utf-8")
        print(f"Report generated from {len(scores)} score file(s).")
    elif args.command == "reproduce":
        result = reproduce(path(args.output), path(args.build_root))
        print(f"Reproduction record written; git commit: {result['git_commit']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
