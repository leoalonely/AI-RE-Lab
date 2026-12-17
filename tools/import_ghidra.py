"""Import actual externally produced Ghidra decompilation into an export package."""
from __future__ import annotations
import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", required=True)
    parser.add_argument("--input", required=True)
    args = parser.parse_args()
    package_path = Path(args.package)
    package = json.loads(package_path.read_text(encoding="utf-8"))
    incoming = json.loads(Path(args.input).read_text(encoding="utf-8"))
    if incoming.get("schema_version") != "1.0" or not isinstance(incoming.get("samples"), list):
        raise SystemExit("invalid Ghidra adapter input")
    by_sample = {sample["sample"]: sample for sample in package["samples"]}
    imported = 0
    for sample in incoming["samples"]:
        name = sample.get("sample")
        if name not in by_sample or not isinstance(sample.get("functions"), list) or not sample["functions"]:
            raise SystemExit(f"unknown sample or empty functions: {name}")
        expected = {item["function_id"] for item in by_sample[name]["functions"]}
        seen = set()
        blocks = []
        for function in sample["functions"]:
            function_id = function.get("function_id")
            if function_id not in expected or function_id in seen or not function.get("decompiled_c"):
                raise SystemExit(f"invalid or duplicate function mapping: {function_id}")
            seen.add(function_id)
            blocks.append(f"/* {function_id} at {function.get('address', 'unknown')} */\n{function['decompiled_c']}")
        output_dir = package_path.parent / "ghidra"
        output_dir.mkdir(parents=True, exist_ok=True)
        output = output_dir / f"{name}.c"
        output.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")
        by_sample[name]["materials"]["ghidra"] = f"ghidra/{name}.c"
        imported += len(seen)
    package["decompiler"] = {"status": "completed", "tool": incoming.get("tool", "Ghidra"), "version": incoming.get("version", "unspecified"), "adapter": "external actual output import"}
    package_path.write_text(json.dumps(package, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Imported actual Ghidra material for {imported} functions.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
