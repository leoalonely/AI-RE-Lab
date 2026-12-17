from __future__ import annotations
from typing import Any

ASSESSMENTS = {"correct", "partial", "incorrect", "refusal"}
COST_FIELDS = {"wall_time_seconds", "rounds", "input_tokens", "output_tokens"}


def _object(value: Any, name: str) -> dict:
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be an object")
    return value


def _required(data: dict, fields: set[str], name: str) -> None:
    missing = sorted(fields - data.keys())
    if missing:
        raise ValueError(f"{name} missing required fields: {', '.join(missing)}")


def validate_response(data: Any) -> dict:
    data = _object(data, "response")
    _required(data, {"schema_version", "experiment_id", "analysis_package", "model", "analysis_cost", "functions", "rewrite"}, "response")
    if data["schema_version"] != "1.0":
        raise ValueError("unsupported response schema_version")
    for key in ("experiment_id", "analysis_package"):
        if not isinstance(data[key], str) or not data[key]:
            raise ValueError(f"{key} must be a non-empty string")
    model = _object(data["model"], "model")
    _required(model, {"name", "responded_at", "parameters", "is_fixture"}, "model")
    if not isinstance(model["name"], str) or not model["name"]:
        raise ValueError("model.name must be a non-empty string")
    if model["responded_at"] is not None and not isinstance(model["responded_at"], str):
        raise ValueError("model.responded_at must be a string or null")
    _object(model["parameters"], "model.parameters")
    if not isinstance(model["is_fixture"], bool):
        raise ValueError("model.is_fixture must be boolean")
    cost = _object(data["analysis_cost"], "analysis_cost")
    _required(cost, COST_FIELDS, "analysis_cost")
    for key in COST_FIELDS:
        value = cost[key]
        if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0):
            raise ValueError(f"analysis_cost.{key} must be non-negative or null")
    if not isinstance(data["functions"], list) or not data["functions"]:
        raise ValueError("functions must be a non-empty array")
    seen = set()
    for index, function in enumerate(data["functions"]):
        function = _object(function, f"functions[{index}]")
        _required(function, {"function_id", "predicted_purpose"}, f"functions[{index}]")
        if not isinstance(function["function_id"], str) or not isinstance(function["predicted_purpose"], str):
            raise ValueError("function_id and predicted_purpose must be strings")
        if function["function_id"] in seen:
            raise ValueError(f"duplicate function_id: {function['function_id']}")
        seen.add(function["function_id"])
    rewrite = _object(data["rewrite"], "rewrite")
    _required(rewrite, {"kind", "sample"}, "rewrite")
    if rewrite["kind"] not in {"fixture", "source", "none"}:
        raise ValueError("rewrite.kind must be fixture, source, or none")
    if not isinstance(rewrite["sample"], str):
        raise ValueError("rewrite.sample must be a string")
    if rewrite["kind"] == "fixture" and not isinstance(rewrite.get("fixture_id"), str):
        raise ValueError("fixture rewrite requires fixture_id")
    if rewrite["kind"] == "source" and not isinstance(rewrite.get("source"), str):
        raise ValueError("source rewrite requires inline source; it is never executed by the host scorer")
    return data


def validate_response_coverage(data: Any, package: Any) -> dict:
    """Require complete, exact function coverage for a real model response."""
    data = _object(data, "response")
    package = _object(package, "analysis_package")
    if data.get("experiment_id") != package.get("experiment_id"):
        raise ValueError("response and analysis_package experiment_id differ")
    expected = [
        function["function_id"]
        for sample in package.get("samples", [])
        for function in sample.get("functions", [])
    ]
    if len(expected) != len(set(expected)) or not expected:
        raise ValueError("analysis_package function IDs must be non-empty and unique")
    actual = [function["function_id"] for function in data.get("functions", [])]
    missing = sorted(set(expected) - set(actual))
    unexpected = sorted(set(actual) - set(expected))
    if missing or unexpected:
        raise ValueError(f"function coverage mismatch; missing={missing}; unexpected={unexpected}")
    return data


def validate_assessments(data: Any) -> dict:
    data = _object(data, "assessments")
    _required(data, {"schema_version", "experiment_id", "function_assessments"}, "assessments")
    if data["schema_version"] != "1.0" or not isinstance(data["function_assessments"], list):
        raise ValueError("invalid assessments schema")
    seen = set()
    for index, item in enumerate(data["function_assessments"]):
        item = _object(item, f"function_assessments[{index}]")
        _required(item, {"function_id", "assessment", "rationale"}, f"function_assessments[{index}]")
        if item["assessment"] not in ASSESSMENTS:
            raise ValueError(f"invalid assessment: {item['assessment']}")
        if not isinstance(item["function_id"], str) or not isinstance(item["rationale"], str):
            raise ValueError("assessment ids and rationales must be strings")
        if item["function_id"] in seen:
            raise ValueError(f"duplicate assessed function: {item['function_id']}")
        seen.add(item["function_id"])
    return data
