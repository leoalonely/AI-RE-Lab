from __future__ import annotations
from datetime import datetime, timezone
import os
from pathlib import Path
import platform
import sys

from .util import ROOT, command_version, find_tool, run, sanitize, write_json


def reproduce(output: Path, build_root: Path) -> dict:
    commit_result = run(["git", "rev-parse", "HEAD"], capture=True, check=False)
    dirty_result = run(["git", "status", "--porcelain"], capture=True, check=False)
    variants = {}
    for variant in "ABC":
        cache = build_root / variant / "CMakeCache.txt"
        data = {"cache_present": cache.exists()}
        if cache.exists():
            values = {}
            for line in cache.read_text(encoding="utf-8", errors="replace").splitlines():
                if line.startswith(("CMAKE_C_COMPILER:FILEPATH=", "CMAKE_GENERATOR:INTERNAL=", "AI_RE_VARIANT:STRING=", "CMAKE_BUILD_TYPE:STRING=")):
                    key, value = line.split("=", 1)
                    values[key] = Path(value).name if key.endswith("COMPILER:FILEPATH") else value
            data["cache"] = values
        variants[variant] = data
    result = {
        "schema_version": "1.0",
        "recorded_at": datetime.now(timezone.utc).isoformat(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "python": sys.version.split()[0],
        "cmake": command_version([find_tool("cmake"), "--version"]),
        "git": command_version(["git", "--version"]),
        "git_commit": commit_result.stdout.strip() if commit_result.returncode == 0 else None,
        "git_dirty": dirty_result.stdout.strip() if dirty_result.returncode == 0 else None,
        "variants": variants,
        "experiment_configuration": {
            "language": "C17",
            "optimization": "Release /O2 /Ob0 for A/B/C sample targets; shared no-inline setting supports per-function anchoring",
            "A": "symbols and full MSVC debug information",
            "B": "release product without /Zi or linker /DEBUG; no extra obfuscation",
            "C": "B plus reversible XOR string hiding; not cryptographic protection",
            "private_holdout_environment_present": bool(os.environ.get("AI_RE_HOLDOUT_DIR")),
            "real_model_api_called_by_reproduce_command": False,
            "historical_real_model_results": "not inferred; consult separately supplied real-model response records",
        },
        "privacy": "No full environment dump, user file inventory, absolute project path, credentials, or API keys recorded.",
    }
    write_json(output, result)
    return result
