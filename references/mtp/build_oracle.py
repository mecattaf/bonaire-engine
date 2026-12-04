#!/usr/bin/env python3
"""Compile named, pinned Garlic sampling functions for a CPU-only workgroup test.

This changes address-space/LDS/thread annotations, never the sampling body.
It is a functional acceptance reference, not a GPU ISA or fast-math proof.
"""
import argparse
import hashlib
import importlib.util
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
PINS = {
    "common.h": "abdcf9c63e97450c83708b74845b172fad876f3db359791fdbfe1498559b78c1",
    "spec.h": "760cf5114d71296289f90ea801823109c7040c59b85859f83bfbf0ad6485bfe2",
}
FUNCTIONS = {
    "common.h": ("exp_", "group_sum", "group_max", "hash32"),
    "spec.h": ("row_stats", "row_p", "uniform01", "draw", "draft_sample", "spec_accept"),
}


def shader_cpu_source():
    path = ROOT / "engines/qwen35/tests/extract_donor.py"
    spec = importlib.util.spec_from_file_location("donor_extractor", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    result = []
    for name, functions in FUNCTIONS.items():
        raw = (ROOT / "kernels/garlic-control/source" / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != PINS[name]:
            raise ValueError(f"sampling source changed: {name}")
        source = raw.decode().replace("\r\n", "\n")
        for function in functions:
            body = module.function(source, function)
            # GPU local arrays are shared by all lanes of this one workgroup.
            body = re.sub(r"(?m)^(\s*)local ([^;\n]+);", r"\1static \2;", body)
            body = re.sub(r"\b(?:global|local)\b", "", body)
            result.append(body)
    return "\n\n".join(result) + "\n"


def build(out, cc="cc"):
    out.mkdir(parents=True, exist_ok=True)
    (out / "shader_cpu.inc").write_text(shader_cpu_source())
    library = out / "libmtp-acceptance-cpu.so"
    subprocess.run([cc, "-std=c11", "-O2", "-march=btver2", "-ffp-contract=off",
                    "-Wall", "-Wextra", "-Werror", "-fPIC", "-shared", "-pthread",
                    "-I", str(out), str(Path(__file__).with_name("workgroup_cpu.c")),
                    "-lm", "-o", str(library)], check=True)
    return library


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cc", default="cc")
    args = parser.parse_args()
    print(build(args.out, args.cc))
