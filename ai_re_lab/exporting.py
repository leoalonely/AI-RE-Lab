from __future__ import annotations
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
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


MAP_SYMBOL = re.compile(r"^\s*[0-9A-Fa-f]+:[0-9A-Fa-f]+\s+(\S+)\s+([0-9A-Fa-f]{16})(?:\s|$)")
INSTRUCTION_ADDRESS = re.compile(r"^\s*([0-9A-Fa-f]{16}):")


def linker_map_symbols(map_path: Path) -> list[tuple[str, int]]:
    if not map_path.exists():
        raise FileNotFoundError(f"linker MAP required for per-function anchoring: {map_path}")
    symbols = []
    for line in map_path.read_text(encoding="utf-8", errors="replace").splitlines():
        match = MAP_SYMBOL.match(line)
        if match:
            symbols.append((match.group(1), int(match.group(2), 16)))
    if not symbols:
        raise ValueError(f"no public addresses parsed from linker MAP: {map_path}")
    return symbols


def export_function_disassembly(sample: str, functions: list[dict], map_path: Path, disassembly_path: Path, output: Path) -> list[dict]:
    """Anchor opaque IDs to complete function bodies without exposing source names."""
    symbols = linker_map_symbols(map_path)
    by_name = {name: address for name, address in symbols}
    ordered_addresses = sorted({address for _, address in symbols})
    disassembly_lines = disassembly_path.read_text(encoding="utf-8", errors="replace").splitlines()
    replacements = {
        item["source_name"]: item["function_id"]
        for item in functions
    }
    exported = []
    for item in functions:
        source_name = item["source_name"]
        if source_name not in by_name:
            raise ValueError(f"catalogued function missing from linker MAP (possible inlining): {source_name}")
        start = by_name[source_name]
        later = [address for address in ordered_addresses if address > start]
        if not later:
            raise ValueError(f"cannot determine function boundary after {source_name}")
        end = later[0]
        body = []
        in_function = False
        for line in disassembly_lines:
            instruction = INSTRUCTION_ADDRESS.match(line)
            if instruction:
                address = int(instruction.group(1), 16)
                in_function = start <= address < end
            if not in_function:
                continue
            if line.strip() and not line.startswith((" ", "\t")):
                continue  # omit original source/symbol labels
            body.append(line)
        if not body:
            raise ValueError(f"no disassembly found for {source_name} at 0x{start:X}")
        text = "\n".join(body) + "\n"
        for original, opaque_id in sorted(replacements.items(), key=lambda pair: len(pair[0]), reverse=True):
            text = text.replace(original, opaque_id)
        relative = f"{sample}/functions/{item['function_id'].replace('.', '_')}.asm"
        destination = output / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(text, encoding="utf-8")
        exported.append({
            "function_id": item["function_id"],
            "entry_address": f"0x{start:X}",
            "disassembly_status": "completed",
            "materials": {"disassembly": relative},
        })
    return exported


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
        if exports["disassembly"]["status"] == "completed":
            function_entries = export_function_disassembly(
                sample,
                catalog["samples"][sample],
                executable.with_suffix(".map"),
                sample_dir / "disassembly.txt",
                output,
            )
        else:
            # Missing dumpbin must not disable the core pipeline, but the prompt
            # will explicitly state that no address-anchored disassembly exists.
            function_entries = [{
                "function_id": item["function_id"],
                "disassembly_status": exports["disassembly"]["status"],
                "materials": {},
            } for item in catalog["samples"][sample]]
        package["samples"].append({
            "sample": sample,
            "binary_name": target,
            "functions": function_entries,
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
    if max_chars < 0:
        raise ValueError("max_chars must be zero (untruncated) or a positive per-material limit")
    package = load_json(package_path)
    template = (ROOT / "prompts" / f"{template_name}.md").read_text(encoding="utf-8")

    def bounded(text: str) -> tuple[str, bool]:
        truncated = max_chars > 0 and len(text) > max_chars
        return (text[:max_chars] if truncated else text), truncated

    sections = []
    all_functions = [item for sample in package["samples"] for item in sample["functions"]]
    for sample in package["samples"]:
        materials = sample["materials"]
        base = package_path.parent
        ids = "\n".join(f"- {item['function_id']}" for item in sample["functions"])
        strings = load_json(base / materials["strings"])
        string_lines = "\n".join(f"- {item['text']}" for item in strings["string_samples"][:100])
        parts = [
            f"## Sample: {sample['sample']}",
            "Function IDs (ground-truth names intentionally omitted):",
            ids,
            "Static string candidates:",
            string_lines or "(none)",
        ]
        symbol_text, symbol_truncated = bounded((base / materials["symbols"]).read_text(encoding="utf-8", errors="replace"))
        parts += ["Symbol tool output" + (" (truncated)" if symbol_truncated else "") + ":", symbol_text]

        anchored = all("disassembly" in item.get("materials", {}) for item in sample["functions"])
        if anchored:
            parts.append("Each function below has its own address-anchored disassembly. Analyze every function independently; do not infer an ID from display order.")
            for item in sample["functions"]:
                text, truncated = bounded((base / item["materials"]["disassembly"]).read_text(encoding="utf-8", errors="replace"))
                parts += [
                    f"### Function: {item['function_id']}",
                    f"Entry address: {item['entry_address']}",
                    "Disassembly" + (" (truncated by an explicit material limit)" if truncated else " (complete extracted function body)") + ":",
                    text,
                ]
        else:
            parts.append("Address-anchored per-function disassembly is unavailable. The following legacy whole-sample material cannot establish a reliable ID-to-address mapping; say insufficient evidence instead of guessing IDs from order.")
            text, truncated = bounded((base / materials["disassembly"]).read_text(encoding="utf-8", errors="replace"))
            parts += ["Whole-sample disassembly" + (" (truncated)" if truncated else "") + ":", text]

        if "ghidra" in materials:
            text, truncated = bounded((base / materials["ghidra"]).read_text(encoding="utf-8", errors="replace"))
            parts += ["Actual imported Ghidra decompilation" + (" (truncated)" if truncated else "") + ":", text]
        sections.append("\n".join(parts))

    function_entries = json.dumps(
        [{"function_id": item["function_id"], "predicted_purpose": "REPLACE WITH YOUR ANALYSIS"} for item in all_functions],
        ensure_ascii=False,
        indent=2,
    )
    prompt = (
        template.replace("{{experiment_id}}", package["experiment_id"])
        .replace("{{variant}}", package["variant"])
        .replace("{{function_entries_json}}", function_entries)
        .replace("{{sections}}", "\n\n".join(sections))
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(prompt, encoding="utf-8")
    write_json(output.with_suffix(".json"), {
        "schema_version": "1.0",
        "experiment_id": package["experiment_id"],
        "variant": package["variant"],
        "prompt": prompt,
        "analysis_package": package,
        "expected_function_ids": [item["function_id"] for item in all_functions],
        "decompiler_status": package["decompiler"]["status"],
    })
