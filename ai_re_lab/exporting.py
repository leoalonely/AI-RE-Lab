from __future__ import annotations
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess

from .exposure import analyze_artifact
from .util import ROOT, load_json, sanitize, write_json

TARGETS = {"math": "math_algorithms.exe", "parser": "text_parser.exe", "fsm": "state_machine.exe"}


def find_dumpbin() -> Path | None:
    found = shutil.which("dumpbin")
    if found:
        return Path(found)
    vswhere = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Microsoft Visual Studio/Installer/vswhere.exe"
    if not vswhere.exists():
        return None
    result = subprocess.run([str(vswhere), "-latest", "-products", "*", "-requires", "Microsoft.VisualStudio.Component.VC.Tools.x86.x64", "-property", "installationPath"], capture_output=True, text=True, check=False)
    if result.returncode != 0 or not result.stdout.strip():
        return None
    candidates = sorted((Path(result.stdout.strip()) / "VC/Tools/MSVC").glob("*/bin/Hostx64/x64/dumpbin.exe"), reverse=True)
    return candidates[0] if candidates else None


def dumpbin_output(tool: Path | None, option: str, executable: Path, output: Path) -> dict:
    if tool is None:
        output.write_text("dumpbin unavailable; this material was not generated.\n", encoding="utf-8")
        return {"status": "unavailable", "option": option}
    env = dict(os.environ)
    env["PATH"] = str(tool.parent) + os.pathsep + env.get("PATH", "")
    result = subprocess.run([str(tool), "/NOLOGO", option, str(executable)], capture_output=True, text=True, errors="replace", env=env, timeout=90, check=False)
    text = sanitize(result.stdout)
    if result.returncode != 0:
        text += "\n" + sanitize(result.stderr) + "\nExport failed; this is not decompiler output.\n"
    output.write_text(text, encoding="utf-8")
    return {"status": "completed" if result.returncode == 0 else "failed", "option": option, "returncode": result.returncode}


def export_materials(variant: str, build_root: Path, config: str, output: Path) -> dict:
    catalog = load_json(ROOT / "catalog/functions.json")
    known_names = [item["source_name"] for entries in catalog["samples"].values() for item in entries]
    output.mkdir(parents=True, exist_ok=True)
    dumpbin = find_dumpbin()
    package = {
        "schema_version": "1.0",
        "experiment_id": f"static-{variant}-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}",
        "variant": variant,
        "configuration": config,
        "decompiler": {"status": "not_run", "detail": "No decompilation is claimed. Optional Ghidra adapter is documented in docs/methodology.md."},
        "samples": [],
    }
    for sample, target in TARGETS.items():
        executable = build_root / variant / config / target
        if not executable.exists():
            raise FileNotFoundError(f"build required before export: {variant}/{config}/{target}")
        sample_dir = output / sample
        sample_dir.mkdir(parents=True, exist_ok=True)
        exposure = analyze_artifact(executable, known_names, sanitize)
        write_json(sample_dir / "strings.json", exposure)
        exports = {
            "headers": dumpbin_output(dumpbin, "/HEADERS", executable, sample_dir / "pe-headers.txt"),
            "symbols": dumpbin_output(dumpbin, "/SYMBOLS", executable, sample_dir / "symbols.txt"),
            "disassembly": dumpbin_output(dumpbin, "/DISASM", executable, sample_dir / "disassembly.txt"),
        }
        package["samples"].append({
            "sample": sample,
            "binary_name": target,
            "functions": [{"function_id": item["function_id"]} for item in catalog["samples"][sample]],
            "materials": {
                "strings": f"{sample}/strings.json",
                "pe_headers": f"{sample}/pe-headers.txt",
                "symbols": f"{sample}/symbols.txt",
                "disassembly": f"{sample}/disassembly.txt",
            },
            "dumpbin": exports,
        })
    write_json(output / "analysis-package.json", package)
    return package


def generate_prompt(package_path: Path, output: Path, template_name: str, max_chars: int) -> None:
    package = load_json(package_path)
    template = (ROOT / "prompts" / f"{template_name}.md").read_text(encoding="utf-8")
    sections = []
    for sample in package["samples"]:
        materials = sample["materials"]
        base = package_path.parent
        ids = "\n".join(f"- {item['function_id']}" for item in sample["functions"])
        strings = load_json(base / materials["strings"])
        string_lines = "\n".join(f"- {item['text']}" for item in strings["string_samples"][:100])
        parts = [f"## Sample: {sample['sample']}", "Function IDs (ground-truth names intentionally omitted):", ids, "Static string candidates:", string_lines or "(none)"]
        material_sections = [("symbols", "Symbol tool output"), ("disassembly", "Disassembly")]
        if "ghidra" in materials:
            material_sections.append(("ghidra", "Actual imported Ghidra decompilation"))
        for key, title in material_sections:
            text = (base / materials[key]).read_text(encoding="utf-8", errors="replace")
            truncated = len(text) > max_chars
            parts += [title + (" (truncated)" if truncated else "") + ":", text[:max_chars]]
        sections.append("\n".join(parts))
    prompt = template.replace("{{experiment_id}}", package["experiment_id"]).replace("{{variant}}", package["variant"]).replace("{{sections}}", "\n\n".join(sections))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(prompt, encoding="utf-8")
    write_json(output.with_suffix(".json"), {
        "schema_version": "1.0",
        "experiment_id": package["experiment_id"],
        "variant": package["variant"],
        "prompt": prompt,
        "analysis_package": package,
        "decompiler_status": package["decompiler"]["status"],
    })
