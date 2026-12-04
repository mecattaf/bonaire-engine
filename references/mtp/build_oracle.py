#!/usr/bin/env python3
"""Compile named, pinned Garlic sampling/recurrent functions for CPU workgroup tests.

Arithmetic bodies remain source-extracted; only address-space/LDS/thread/unroll
annotations change. The harness explicitly substitutes rsq with 1/sqrtf. This
is a functional CPU reference, not a GPU ISA or fast-math equality proof.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
PINS = {
    "common.h": "abdcf9c63e97450c83708b74845b172fad876f3db359791fdbfe1498559b78c1",
    "spec.h": "760cf5114d71296289f90ea801823109c7040c59b85859f83bfbf0ad6485bfe2",
    "prefill.h": "6e99e4a237126033bf993e3cb94e4c3db9ae0958949a28fa72857dc714ee15dd",
}
FUNCTIONS = {
    "common.h": ("exp_", "group_sum", "group_max", "hash32"),
    "spec.h": ("row_stats", "row_p", "uniform01", "draw", "draft_sample", "spec_accept"),
}


def selected_functions(include_recurrent):
    selected = dict(FUNCTIONS)
    if include_recurrent:
        selected["spec.h"] += ("conv_silu_rows_v", "conv_commit", "delta_rows_v")
        selected["prefill.h"] = ("conv_silu_rows", "delta_rows")
    return selected


def shader_cpu_source(include_recurrent=False):
    path = ROOT / "engines/qwen35/tests/extract_donor.py"
    spec = importlib.util.spec_from_file_location("donor_extractor", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    result = []
    for name, functions in selected_functions(include_recurrent).items():
        raw = (ROOT / "kernels/garlic-control/source" / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != PINS[name]:
            raise ValueError(f"sampling source changed: {name}")
        source = raw.decode().replace("\r\n", "\n")
        for function in functions:
            body = module.function(source, function)
            # GPU local arrays are shared by all lanes of this one workgroup.
            body = re.sub(r"(?m)^(\s*)local ([^;\n]+);", r"\1static \2;", body)
            body = re.sub(r"\b(?:global|local)\b", "", body)
            # Unrolling is a GPU compiler hint, not arithmetic.
            body = re.sub(r"(?m)^#pragma unroll\n", "", body)
            result.append(body)
    return "\n\n".join(result) + "\n"


def build(out, cc="cc"):
    out.mkdir(parents=True, exist_ok=True)
    generated = shader_cpu_source(include_recurrent=True)
    (out / "shader_cpu.inc").write_text(generated)
    (out / "source-binding.json").write_text(json.dumps({
        "sources": PINS, "functions": selected_functions(True),
        "generated_sha256": hashlib.sha256(generated.encode()).hexdigest(),
        "transformations": ["address-space annotations erased", "workgroup local arrays shared static",
                            "GPU unroll hints erased", "LID/GID supplied by CPU harness",
                            "rsq mapped to 1.0f/sqrtf(x)"],
        "cpu_source_functional_only": True, "gpu_executed": False,
        "gpu_fast_math_equality_proven": False}, indent=2) + "\n")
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
