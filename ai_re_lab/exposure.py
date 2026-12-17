from __future__ import annotations
from pathlib import Path
import re
from typing import Iterable

ASCII_RE = re.compile(rb"[ -~]{4,}")
UTF16_RE = re.compile(rb"(?:[ -~]\x00){4,}")
SOURCE_RE = re.compile(r"(?:[A-Za-z]:[\\/][^\r\n]*?\.(?:c|pdb)|[\\/][^\r\n]*?\.(?:c|pdb))", re.IGNORECASE)


def _limited_strings(matches: Iterable[re.Match[bytes]], encoding: str, limit: int = 200) -> tuple[int, list[dict]]:
    total = 0
    values = []
    for match in matches:
        total += 1
        if len(values) < limit:
            values.append({"offset": match.start(), "text": match.group().decode(encoding, errors="replace")})
    return total, values


def analyze_artifact(path: Path, known_names: list[str], sanitize) -> dict:
    data = path.read_bytes()
    ascii_count, ascii_values = _limited_strings(ASCII_RE.finditer(data), "ascii")
    utf16_count, utf16_values = _limited_strings(UTF16_RE.finditer(data), "utf-16le")
    raw_combined = "\n".join(item["text"] for item in ascii_values + utf16_values)
    source_paths = sorted({sanitize(match.group()) for match in SOURCE_RE.finditer(raw_combined)})
    for item in ascii_values + utf16_values:
        item["text"] = sanitize(item["text"])
    meaningful = [name for name in known_names if name.encode("utf-8") in data]
    return {
        "artifact": path.name,
        "size_bytes": len(data),
        "ascii_string_candidates": ascii_count,
        "utf16le_string_candidates": utf16_count,
        "meaningful_known_function_names": meaningful,
        "source_path_candidates": source_paths,
        "string_samples_truncated": ascii_count + utf16_count > 400,
        "string_samples": ascii_values + utf16_values,
    }


def limitation_note() -> str:
    return ("Heuristic candidate counts are not semantic proof of usefulness. Scanner minima are four "
            "printable characters; at most 200 ASCII and 200 UTF-16LE samples are retained. PE/PDB "
            "metadata can inflate counts, encoded strings can evade them, and dynamic analysis is out of scope.")
