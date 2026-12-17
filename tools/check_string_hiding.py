"""Binary-level smoke checks that experiment C removed selected plaintext outputs."""
from __future__ import annotations
import argparse
from pathlib import Path

TARGETS = {
    "math": ("math_algorithms.exe", [b"error:number", b"error:overflow", b"error:bounds", b"usage: math_algorithms"]),
    "parser": ("text_parser.exe", [b"error:duplicate", b"error:too-many-records", b"usage: text_parser"]),
    "fsm": ("state_machine.exe", [b"error:transition", b"usage: state_machine", b"next="]),
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--build-root", default="build")
    parser.add_argument("--config", default="Release")
    args = parser.parse_args()
    for sample, (target, probes) in TARGETS.items():
        baseline = (Path(args.build_root) / "B" / args.config / target).read_bytes()
        hidden = (Path(args.build_root) / "C" / args.config / target).read_bytes()
        for probe in probes:
            if probe not in baseline:
                raise SystemExit(f"B/{sample} missing expected baseline probe: {probe!r}")
            if probe in hidden:
                raise SystemExit(f"C/{sample} retains selected plaintext: {probe!r}")
        print(f"PASS {sample}: {len(probes)} selected plaintext strings present in B and absent in C")
    print("Note: these probes validate the obfuscation implementation, not security against recovery.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
