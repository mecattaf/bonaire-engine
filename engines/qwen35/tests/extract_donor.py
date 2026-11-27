#!/usr/bin/env python3
"""Extract only named Garlic scheduling functions for a recording-only oracle.

The production runtime never compiles the oracle. No Orbis allocator, loader,
API server, Sony initialization or GPU submission is retained in this fixture.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

PIN = "e8263d9cea086297d826092b668d5c86a89a793a"
FUNCTIONS = ("args_v", "W", "swar_variant", "swar_chunk", "swar_mm", "matvec", "step",
             "mm_with", "mmr", "prefill", "engine_state_size", "engine_state_copy", "engine_run")

def function(source, name):
    pattern = re.compile(r"(?m)^(?:static\s+)?(?:const\s+)?[\w* ]+\b" + re.escape(name) + r"\([^;{]*\)\s*\{")
    matches = list(pattern.finditer(source))
    if len(matches) != 1:
        raise ValueError(f"expected exactly one definition: {name}, got {len(matches)}")
    start = matches[0].start()
    brace = source.index("{", matches[0].start())
    depth = 0
    state = "code"
    i = brace
    while i < len(source):
        c = source[i]
        nxt = source[i:i+2]
        if state == "code":
            if nxt == "//": state = "line"; i += 2; continue
            if nxt == "/*": state = "block"; i += 2; continue
            if c in ('"', "'"): state = c
            elif c == "{": depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0: return source[start:i+1]
        elif state == "line":
            if c == "\n": state = "code"
        elif state == "block":
            if nxt == "*/": state = "code"; i += 2; continue
        elif c == "\\": i += 2; continue
        elif c == state: state = "code"
        i += 1
    raise ValueError("unterminated function: " + name)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--donor", type=Path, required=True)
    p.add_argument("--out", type=Path, default=Path(__file__).parent / "donor")
    args = p.parse_args()
    actual = subprocess.check_output(["git", "-C", str(args.donor), "rev-parse", "HEAD"], text=True).strip()
    if actual != PIN: raise SystemExit("wrong Garlic donor revision: " + actual)
    source_raw = subprocess.check_output(["git", "-C", str(args.donor), "show", PIN + ":chat/engine.c"])
    source = source_raw.decode().replace("\r\n", "\n").replace("\r", "\n")
    fragments = {name: function(source, name) for name in FUNCTIONS}
    args.out.mkdir(parents=True, exist_ok=True)
    header_raw = subprocess.check_output(["git", "-C", str(args.donor), "show", PIN + ":chat/engine.h"])
    header = header_raw.decode().replace("\r\n", "\n").replace("\r", "\n")
    (args.out / "engine.h").write_text(header)
    prefix = ("/* SPDX-License-Identifier: GPL-3.0-only\n"
              f" * Extracted unchanged scheduling functions from Garlic {PIN}.\n"
              " * Recording stub supplies dispatch/begin/submit. Test oracle only.\n */\n")
    macro_start = source.index("#define NARGS_(")
    macro_end = source.index("static void dispatch(", macro_start)
    macros = source[macro_start:macro_end].strip()
    text = prefix + fragments.pop("args_v") + "\n\n" + macros + "\n\n"
    text += fragments.pop("W") + "\n\n"
    globals_line = "static const uint32_t swar_waves[5] = {4, 8, 16, 8, 8}, swar_split[5] = {1, 1, 1, 2, 4};"
    if globals_line not in source: raise ValueError("SWAR constants changed")
    text += globals_line + "\nint swar_fixed = -1;\n\n"
    for name in FUNCTIONS:
        if name in fragments: text += fragments[name] + "\n\n"
    (args.out / "schedule.inc").write_text(text)
    receipt = {"source_repo": "https://github.com/leonardo-alegria/garlic-llm",
               "source_pin": PIN, "license": "GPL-3.0-only", "purpose": "recording-only schedule oracle",
               "source_sha256": hashlib.sha256(source_raw).hexdigest(),
               "functions": {name: hashlib.sha256(function(source, name).encode()).hexdigest() for name in FUNCTIONS},
               "output_sha256": hashlib.sha256(text.encode()).hexdigest(),
               "executed_gpu_code": False}
    (args.out / "provenance.json").write_text(json.dumps(receipt, indent=2) + "\n")

if __name__ == "__main__": main()
