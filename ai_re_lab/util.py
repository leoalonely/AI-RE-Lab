from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
from typing import Any, Sequence

ROOT = Path(__file__).resolve().parents[1]


def load_json(path: str | Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path: str | Path, data: Any) -> None:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha256(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def sanitize(text: str) -> str:
    root = str(ROOT)
    return text.replace(root, "<PROJECT>").replace(root.replace("\\", "/"), "<PROJECT>")


def display_path(path: str | Path) -> str:
    try:
        return Path(path).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return Path(path).name


def find_tool(name: str) -> str:
    found = shutil.which(name)
    if found:
        return found
    known = {
        "cmake": [Path(r"C:\Program Files\CMake\bin\cmake.exe")],
        "ctest": [Path(r"C:\Program Files\CMake\bin\ctest.exe")],
        "gh": [Path(r"C:\Program Files\GitHub CLI\gh.exe")],
    }
    for candidate in known.get(name, []):
        if candidate.exists():
            return str(candidate)
    raise RuntimeError(f"required tool not found on PATH: {name}")


def run(arguments: Sequence[str], *, capture: bool = False, check: bool = True) -> subprocess.CompletedProcess[str]:
    print("+ " + subprocess.list2cmdline(list(arguments)), flush=True)
    return subprocess.run(
        list(arguments), cwd=ROOT, text=True, capture_output=capture, check=check,
        env={**os.environ, "PYTHONUTF8": "1"},
    )


def command_version(arguments: Sequence[str]) -> str | None:
    try:
        result = run(arguments, capture=True, check=False)
    except (OSError, RuntimeError):
        return None
    output = (result.stdout or result.stderr).strip()
    return sanitize(output.splitlines()[0]) if result.returncode == 0 and output else None
