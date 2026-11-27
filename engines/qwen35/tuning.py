#!/usr/bin/env python3
"""Convert a hash-pinned Orbis tuning JSON fixture to a bounded BTUN record.

The JSON remains the source fixture. Conversion preserves its raw SHA256 and
all exported choices. No model weights, downloads, compiler or GPU are used.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
HEADER = struct.Struct("<4sII32siIQII")
SWAR = struct.Struct("<III4B")
MM = struct.Struct("<IIIII32s32s")
MAX_JSON_BYTES = 16384
MAX_BINARY_BYTES = HEADER.size + 24 * SWAR.size + 8 * MM.size

class TuningError(ValueError):
    status = 10

class UnsupportedTuning(TuningError):
    status = 30

def _integer(value, name, lower=0, upper=0xFFFFFFFF):
    if type(value) is not int or not lower <= value <= upper:
        raise TuningError(f"{name} must be an integer in {lower}..{upper}")
    return value

def _keys(obj, expected, name):
    if not isinstance(obj, dict) or set(obj) != set(expected):
        raise TuningError(f"{name} has missing or unsupported fields")

def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result: raise TuningError("duplicate JSON field: " + key)
        result[key] = value
    return result

def _name(name, manifest, fmt, rows):
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,30}", name):
        raise TuningError("MM kernel name is outside the bounded symbol ABI")
    if name not in manifest: raise UnsupportedTuning("MM kernel absent from canonical bundle: " + name)
    prefix = "mm_q3i_" if fmt == 5 else "mm_q4i_"
    if not name.startswith(prefix): raise TuningError("MM kernel codec differs from shape key")
    suffix = name[len(prefix):]
    expected = {"rows": 16, "r8": 8, "r32": 32, "w16": 16, "w32": 32}.get(suffix)
    if expected != rows: raise TuningError("MM rows_per_group differs from kernel schedule")
    return name.encode("ascii").ljust(32, b"\0")

def convert(raw, expected_source_sha256, kernel_manifest):
    if kernel_manifest.get("bundle_sha256") != "5e06cd28a07f37ed858bf77c9e1feee079a5d5cf8f953f93c053a62cee8e20fa":
        raise UnsupportedTuning("BTUN control recipe requires the unchanged canonical bundle")
    if not isinstance(raw, bytes) or not 1 <= len(raw) <= MAX_JSON_BYTES:
        raise TuningError("Orbis tuning JSON exceeds its bounded export size")
    if not re.fullmatch(r"[0-9a-f]{64}", expected_source_sha256 or ""):
        raise TuningError("expected Orbis source SHA256 is mandatory")
    source_sha = hashlib.sha256(raw).hexdigest()
    if source_sha != expected_source_sha256: raise TuningError("Orbis tuning JSON SHA256 mismatch")
    try: obj = json.loads(raw, object_pairs_hook=_unique_pairs)
    except (UnicodeError, json.JSONDecodeError) as exc: raise TuningError("invalid tuning JSON") from exc
    _keys(obj, ("schema_version", "swar_fixed", "pf_rows", "yp_rows", "swar", "mm"), "tuning")
    if _integer(obj["schema_version"], "schema_version") != 1: raise UnsupportedTuning("unsupported tuning schema")
    fixed = _integer(obj["swar_fixed"], "swar_fixed", -1, 4)
    if fixed == 2: raise UnsupportedTuning("global w16 selects absent canonical q3 providers")
    pf_rows = _integer(obj["pf_rows"], "pf_rows", 1, 64)
    if pf_rows > 32: raise UnsupportedTuning("Neo prompt geometry is not the Liverpool control recipe")
    partial = _integer(obj["yp_rows"], "yp_rows", 128, 12416)
    if partial % 128: raise TuningError("yp_rows must contain whole SWAR row tiles")
    if not isinstance(obj["swar"], list) or len(obj["swar"]) > 24: raise TuningError("SWAR table exceeds 24 entries")
    if not isinstance(obj["mm"], list) or len(obj["mm"]) > 8: raise TuningError("MM table exceeds 8 entries")
    providers = {k["name"] for k in kernel_manifest["kernels"]}
    body = bytearray()
    seen = set()
    variants = ("w4", "w8", "w16", "w8_s2", "w8_s4")
    for entry in obj["swar"]:
        _keys(entry, ("rows", "cols", "fmt", "variants"), "SWAR entry")
        rows = _integer(entry["rows"], "rows", 128)
        cols = _integer(entry["cols"], "cols", 32)
        fmt = _integer(entry["fmt"], "fmt")
        if rows % 128 or cols % 32 or fmt not in (6, 8): raise TuningError("invalid SWAR shape/codec")
        key = (rows, cols, fmt)
        if key in seen: raise TuningError("duplicate SWAR shape key")
        seen.add(key)
        choices = entry["variants"]
        if not isinstance(choices, list) or len(choices) != 4: raise TuningError("SWAR entry needs four token-count choices")
        choices = [_integer(v, "variant", 0, 4) for v in choices]
        for n, choice in enumerate(choices, 1):
            name = f"swar{'3' if fmt == 8 else ''}_mv{n}_{variants[choice]}"
            if name not in providers: raise UnsupportedTuning("SWAR provider absent from canonical bundle: " + name)
        body += SWAR.pack(rows, cols, fmt, *choices)
    seen.clear()
    for entry in obj["mm"]:
        _keys(entry, ("rows", "cols", "fmt", "rows_per_group", "kernels"), "MM entry")
        rows = _integer(entry["rows"], "rows", 64)
        cols = _integer(entry["cols"], "cols", 32)
        fmt = _integer(entry["fmt"], "fmt")
        if rows % 64 or cols % 32 or fmt not in (3, 5): raise TuningError("invalid MM shape/codec")
        key = (rows, cols, fmt)
        if key in seen: raise TuningError("duplicate MM shape key")
        seen.add(key)
        choices, names = entry["rows_per_group"], entry["kernels"]
        if not isinstance(choices, list) or len(choices) != 2 or not isinstance(names, list) or len(names) != 2:
            raise TuningError("MM entry needs both batch-size choices")
        choices = [_integer(v, "rows_per_group", 1, 32) for v in choices]
        body += MM.pack(rows, cols, fmt, *choices, *[_name(name, providers, fmt, r) for name, r in zip(names, choices)])
    binary = HEADER.pack(b"BTUN", 1, HEADER.size + len(body), bytes.fromhex(source_sha), fixed,
                         pf_rows, partial, len(obj["swar"]), len(obj["mm"])) + body
    if len(binary) > MAX_BINARY_BYTES: raise TuningError("BTUN exceeds fixed parser bounds")
    receipt = {"schema_version": 1, "source_json_sha256": source_sha,
               "kernel_bundle_sha256": kernel_manifest["bundle_sha256"],
               "binary_sha256": hashlib.sha256(binary).hexdigest(), "binary_bytes": len(binary),
               "swar_entries": len(obj["swar"]), "mm_entries": len(obj["mm"]),
               "swar_fixed": fixed, "pf_rows": pf_rows, "yp_rows": partial,
               "provenance": "converted hash-pinned tuning JSON; no execution", "console_qualified": False}
    return binary, receipt

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source_json", type=Path)
    p.add_argument("--expected-sha256", required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--receipt", type=Path, required=True)
    p.add_argument("--kernel-manifest", type=Path, default=ROOT / "kernels/garlic-control/manifest.json")
    args = p.parse_args()
    try:
        binary, receipt = convert(args.source_json.read_bytes(), args.expected_sha256,
                                  json.loads(args.kernel_manifest.read_text()))
        with args.out.open("xb") as f: f.write(binary)
        with args.receipt.open("x") as f: json.dump(receipt, f, indent=2); f.write("\n")
    except TuningError as exc:
        print(str(exc), file=sys.stderr); return exc.status
    except (OSError, ValueError, KeyError) as exc:
        print(str(exc), file=sys.stderr); return 20
    print(json.dumps(receipt))
    return 0

if __name__ == "__main__": raise SystemExit(main())
