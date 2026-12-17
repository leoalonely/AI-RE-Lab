from __future__ import annotations
import json
from pathlib import Path


def _cell(value) -> str:
    if isinstance(value, (dict, list)):
        value = json.dumps(value, ensure_ascii=False)
    return str(value).replace("|", "\\|").replace("\n", "<br>")


def render_report(scores: list[dict]) -> str:
    all_fixtures = all(score["result_type"] == "controlled_fixture" for score in scores)
    lines = ["# AI-RE-Lab report", ""]
    if all_fixtures:
        lines += ["**Synthetic controlled-fixture pipeline validation — not an AI benchmark.**", "", "Pipeline validation completed; no real-model benchmark has been run.", ""]
    else:
        lines += ["This report includes a real model response. Single responses are not deterministic conclusions; consult methodology and raw traces.", ""]
    for score in scores:
        lines += [f"## Experiment `{score['experiment_id']}`", "", f"Result type: `{score['result_type']}`", "", f"Response SHA-256: `{score['traceability']['response_sha256']}`", "", "### Function-purpose assessments", ""]
        stats = score["function_purpose"]
        lines += [f"Weighted score (correct=1, partial=0.5): **{stats['accuracy_correct_1_partial_half']:.3f}**. Counts: `{json.dumps(stats['counts'])}`.", "", "| Function | Predicted purpose | Assessment | Reviewer rationale |", "|---|---|---|---|"]
        for row in stats["rows"]:
            lines.append(f"| {_cell(row['function_id'])} | {_cell(row['predicted_purpose'])} | {_cell(row['assessment'])} | {_cell(row['reviewer_rationale'])} |")
        lines += ["", "Ground-truth purposes and full original responses are retained in the score JSON.", "", "### Functional restoration", ""]
        functional = score["functional_restoration"]
        lines.append(f"Status: `{functional['status']}`; all passed: `{functional.get('all_passed')}`.")
        if functional.get("total") is not None:
            lines += ["", f"Observed behavior: **{functional['passed']}/{functional['total']}** cases passed. Scope: `{functional.get('scope', functional.get('suite_scope'))}`.", "", "| Case | Result | Expected | Actual |", "|---|---|---|---|"]
            for case in functional.get("cases", []):
                lines.append(f"| {_cell(case.get('name'))} | {'PASS' if case.get('passed') else 'FAIL'} | {_cell(case.get('expected'))} | {_cell(case.get('actual'))} |")
        if functional.get("reason"):
            lines += ["", functional["reason"]]
        lines += ["", "### Analysis cost", "", "```json", json.dumps(score["analysis_cost"], ensure_ascii=False, indent=2), "```", "", "Null values mean not measured; they are never replaced with estimates.", "", "### Variant behavior, information exposure, and cost", ""]
        defense = score["defense_cost_and_exposure"]
        lines += [defense["measurement_conditions"]["timing_scope"], "", "| Variant | Sample | Public behavior | Binary bytes | Median process seconds | Benchmark stdout |", "|---|---|---|---:|---:|---|"]
        for variant, variant_data in defense["variants"].items():
            for sample, sample_data in variant_data["samples"].items():
                behavior = variant_data["behavior"][sample]
                binary = sample_data["artifacts"][0]
                benchmark = sample_data["benchmark"]
                lines.append(f"| {variant} | {sample} | {behavior['passed']}/{behavior['total']} | {binary['size_bytes']} | {benchmark['median_process_wall_seconds']:.6f} | {_cell(benchmark['stdout'])} |")
        lines += ["", "| Variant | Sample | Artifact | ASCII candidates | UTF-16LE candidates | Known function names | Source paths |", "|---|---|---|---:|---:|---|---|"]
        for variant, variant_data in defense["variants"].items():
            for sample, sample_data in variant_data["samples"].items():
                for artifact in sample_data["artifacts"]:
                    lines.append(f"| {variant} | {sample} | {_cell(artifact['artifact'])} | {artifact['ascii_string_candidates']} | {artifact['utf16le_string_candidates']} | {_cell(artifact['meaningful_known_function_names'])} | {_cell(artifact['source_path_candidates'])} |")
        lines += ["", "**Exposure limitations:** " + defense["exposure_limitations"], ""]
    return "\n".join(lines) + "\n"
