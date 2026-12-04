#!/usr/bin/env python3
"""Generate pinned Garlic token files using the donor's own C tokenizer."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

PIN = "0dbdb782c57c2e686d8e2320cbd1dc78231a48ee"

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--donor", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--cc", default="cc")
    args = p.parse_args()
    rev = subprocess.check_output(["git", "-C", str(args.donor), "rev-parse", "HEAD"], text=True).strip()
    if rev != PIN: p.error("donor revision differs from pinned fork")
    args.out.mkdir(parents=True, exist_ok=True)
    tokenizer = args.donor / "chat/assets/tokenizer.bin"
    manifest = {"schema_version": 1, "family": "garlic-qwen35-9b-control", "source_revision": rev,
                "tokenizer_sha256": sha(tokenizer), "generator_sha256": sha(Path(__file__).with_name("prompt_gen.c")),
                "purpose": "Fixed matched token-ID prompts, adapted from donor kv_case; not a semantic quality benchmark",
                "prompts": []}
    with tempfile.TemporaryDirectory(prefix="bonaire-prompts-") as build:
        binary = Path(build) / "prompt-gen"
        subprocess.run([args.cc, "-std=c11", "-O2", "-march=btver2", "-Wall", "-Wextra",
                        "-I", str(args.donor / "chat"), str(Path(__file__).with_name("prompt_gen.c")),
                        str(args.donor / "chat/tokenizer.c"), "-o", str(binary)], check=True)
        for name in ("short", "4k", "16k", "generation"):
            dest = args.out / (name + ".u32")
            subprocess.run([str(binary), str(tokenizer), name, str(dest)], check=True)
            count = dest.stat().st_size // 4
            manifest["prompts"].append({"id": name, "context_class": "short" if name == "generation" else name, "file": dest.name,
                                        "tokens": count, "sha256": sha(dest), "max_new": 256 if name == "generation" else 128,
                                        "minimum_cap": 16384 if name in ("16k", "generation") else 8192})
    (args.out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")

if __name__ == "__main__": main()
