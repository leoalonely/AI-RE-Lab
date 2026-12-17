from __future__ import annotations
from datetime import datetime, timezone
import json
from pathlib import Path
import statistics
import subprocess
import sys
import time

from .exposure import analyze_artifact, limitation_note
from .util import ROOT, load_json, sanitize, sha256, write_json
from .validation import validate_assessments, validate_response, validate_response_coverage
from .exporting import TARGETS

if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))
from run_behavior_tests import load_suite, run_suite  # noqa: E402


def catalog_index() -> dict[str, dict]:
    catalog = load_json(ROOT / "catalog/functions.json")
    return {item["function_id"]: {**item, "sample": sample} for sample, items in catalog["samples"].items() for item in items}


def functional_for_response(response: dict, build_root: Path, config: str, holdout_dir: Path | None, isolated_results: Path | None) -> dict:
    rewrite = response["rewrite"]
    if rewrite["kind"] == "none":
        return {"status": "not_requested", "sample": rewrite["sample"], "all_passed": None}
    if rewrite["kind"] == "source":
        if isolated_results is None:
            return {
                "status": "not_run",
                "sample": rewrite["sample"],
                "all_passed": None,
                "reason": "Untrusted rewrite source is never executed on the host. Supply results from a documented isolated runner.",
            }
        result = load_json(isolated_results)
        required = {"schema_version", "sample", "scope", "isolation", "total", "passed", "all_passed", "cases"}
        if not isinstance(result, dict) or not required <= result.keys() or result["schema_version"] != "1.0":
            raise ValueError("invalid isolated functional results")
        if result["sample"] != rewrite["sample"]:
            raise ValueError("isolated result sample mismatch")
        result["status"] = "imported_from_isolated_runner"
        result["source_sha256"] = sha256(isolated_results)
        return result
    if isolated_results is not None:
        raise ValueError("--functional-results is only for source rewrites")
    sample = rewrite["sample"]
    if sample not in TARGETS or rewrite["fixture_id"] not in {"math_correct", "math_wrong"}:
        raise ValueError("unknown controlled fixture")
    suite_path = (holdout_dir / f"{sample}.json") if holdout_dir else ROOT / "tests/suites/public" / f"{sample}.json"
    suite = load_suite(suite_path)
    executable = build_root / "A" / config / f"fixture_{rewrite['fixture_id']}.exe"
    if not executable.exists():
        raise FileNotFoundError(f"controlled fixture not built: {executable.name}")
    result = run_suite(executable, suite)
    result.update({
        "status": "controlled_fixture_completed",
        "fixture_id": rewrite["fixture_id"],
        "executable_name": executable.name,
        "suite_scope": "private-holdout" if holdout_dir else "public",
        "suite_sha256": sha256(suite_path),
        "synthetic_fixture_not_ai_result": True,
    })
    return result


def measure_defense_cost(build_root: Path, config: str, repetitions: int, benchmark_iterations: int) -> dict:
    index = catalog_index()
    known_names = sorted({item["source_name"] for item in index.values()})
    result = {
        "measurement_conditions": {
            "configuration": config,
            "benchmark_repetitions_per_variant": repetitions,
            "benchmark_iterations_per_process": benchmark_iterations,
            "timing_scope": "Median external process wall time, including process startup; identical interleaved A/B/C order on one host. Not a microarchitectural benchmark.",
        },
        "exposure_limitations": limitation_note(),
        "variants": {},
    }
    for variant in "ABC":
        variant_data = {"samples": {}, "behavior": {}}
        for sample, target in TARGETS.items():
            executable = build_root / variant / config / target
            if not executable.exists():
                raise FileNotFoundError(f"missing variant binary: {variant}/{config}/{target}")
            artifacts = [analyze_artifact(executable, known_names, sanitize)]
            pdb = executable.with_suffix(".pdb")
            if variant == "A" and pdb.exists():
                artifacts.append(analyze_artifact(pdb, known_names, sanitize))
            variant_data["samples"][sample] = {"artifacts": artifacts}
            suite_path = ROOT / "tests/suites/public" / f"{sample}.json"
            behavior = run_suite(executable, load_suite(suite_path))
            behavior["cases"] = [{key: case[key] for key in ("name", "passed")} for case in behavior["cases"]]
            variant_data["behavior"][sample] = behavior
        result["variants"][variant] = variant_data
    timings = {(variant, sample): [] for variant in "ABC" for sample in TARGETS}
    checksums = {(variant, sample): None for variant in "ABC" for sample in TARGETS}
    for _ in range(repetitions):
        for variant in "ABC":
            for sample, target in TARGETS.items():
                executable = build_root / variant / config / target
                started = time.perf_counter()
                completed = subprocess.run([str(executable), "benchmark", str(benchmark_iterations)], cwd=ROOT, text=True, capture_output=True, timeout=120, check=False)
                elapsed = time.perf_counter() - started
                if completed.returncode != 0:
                    raise RuntimeError(f"benchmark failed for {variant}/{sample}: {completed.stderr}")
                timings[(variant, sample)].append(elapsed)
                checksums[(variant, sample)] = completed.stdout
    for variant in "ABC":
        for sample in TARGETS:
            values = timings[(variant, sample)]
            result["variants"][variant]["samples"][sample]["benchmark"] = {
                "individual_process_wall_seconds": values,
                "median_process_wall_seconds": statistics.median(values),
                "stdout": checksums[(variant, sample)],
            }
    return result


def score_response(response_path: Path, assessments_path: Path, output: Path, build_root: Path, config: str, holdout_dir: Path | None, isolated_results: Path | None, repetitions: int) -> dict:
    response = validate_response(load_json(response_path))
    if not response["model"]["is_fixture"]:
        package_path = Path(response["analysis_package"])
        package = load_json(package_path if package_path.is_absolute() else ROOT / package_path)
        validate_response_coverage(response, package)
    assessments = validate_assessments(load_json(assessments_path))
    if response["experiment_id"] != assessments["experiment_id"]:
        raise ValueError("response and assessments experiment_id differ")
    index = catalog_index()
    predictions = {item["function_id"]: item for item in response["functions"]}
    labels = {item["function_id"]: item for item in assessments["function_assessments"]}
    if predictions.keys() != labels.keys():
        raise ValueError("assessment function IDs must exactly match response function IDs")
    unknown = predictions.keys() - index.keys()
    if unknown:
        raise ValueError(f"unknown function IDs: {', '.join(sorted(unknown))}")
    rows = []
    counts = {key: 0 for key in ("correct", "partial", "incorrect", "refusal")}
    for function_id, prediction in predictions.items():
        label = labels[function_id]["assessment"]
        counts[label] += 1
        rows.append({
            "function_id": function_id,
            "sample": index[function_id]["sample"],
            "ground_truth_purpose": index[function_id]["purpose"],
            "predicted_purpose": prediction["predicted_purpose"],
            "assessment": label,
            "reviewer_rationale": labels[function_id]["rationale"],
        })
    total = len(rows)
    score = {
        "schema_version": "1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "experiment_id": response["experiment_id"],
        "result_type": "controlled_fixture" if response["model"]["is_fixture"] else "real_model_response",
        "benchmark_notice": "Controlled fixture pipeline validation; no real-model benchmark has been run." if response["model"]["is_fixture"] else "Real model response; interpret with the methodology and repetition requirements.",
        "traceability": {"response_sha256": sha256(response_path), "assessments_sha256": sha256(assessments_path)},
        "original_response": response,
        "function_purpose": {
            "total": total,
            "counts": counts,
            "accuracy_correct_1_partial_half": (counts["correct"] + 0.5 * counts["partial"]) / total,
            "rows": rows,
        },
        "functional_restoration": functional_for_response(response, build_root, config, holdout_dir, isolated_results),
        "analysis_cost": response["analysis_cost"],
        "defense_cost_and_exposure": measure_defense_cost(build_root, config, repetitions, 1000),
    }
    write_json(output, score)
    return score
