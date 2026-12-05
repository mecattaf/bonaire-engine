#!/usr/bin/env python3
"""Audit executable instruction streams for the PS4 Jaguar ISA exclusions.

This complements -march=btver2 and QEMU execution. It is not a proof that every
control-flow path has been executed. Run the disassembler on the build host.
"""
import argparse
import json
from pathlib import Path
import re
import subprocess

BMI2 = {"bzhi", "pdep", "pext", "mulx", "sarx", "shlx", "shrx", "rorx"}
AVX2 = {"vpermd", "vpermps", "vpermq", "vpermpd", "vperm2i128", "vextracti128", "vinserti128", "vbroadcasti128", "vpmaskmovd", "vpmaskmovq", "vpsllvd", "vpsllvq", "vpsravd", "vpsrlvd", "vpsrlvq"}
# VPTEST has a 256-bit AVX encoding; integer YMM operands alone do not
# imply AVX2. LLVM 21.1.8 avxintrin.h exposes it with target("avx").
AVX1_YMM_EXCEPTIONS = {"vpermilps", "vpermilpd", "vperm2f128", "vptest"}
INSTRUCTION = re.compile(r"^\s*([0-9a-f]+):\s+(?:[0-9a-f]{2}\s+)+([a-z][a-z0-9_.]*)\s*(.*)$")

def audit(path, objdump="objdump"):
    dump = subprocess.run([objdump, "-d", "-M", "intel", str(path)], capture_output=True, text=True, check=True).stdout
    rejected = []
    count = 0
    for line in dump.splitlines():
        match = INSTRUCTION.match(line)
        if not match:
            continue
        address, op, operands = match.groups()
        count += 1
        reason = None
        if op in BMI2:
            reason = "BMI2"
        elif op.startswith(("vfm", "vfnm")):
            reason = "FMA"
        elif "zmm" in operands or re.search(r"\bk[0-7]\b", operands) or op.startswith(("kmov", "kortest", "ktest", "kand", "kor", "kxor", "knot", "kshift", "kunpck")):
            reason = "AVX512"
        elif op in AVX2 or op.startswith(("vpbroadcast", "vpgather")):
            reason = "AVX2"
        elif op.startswith("vp") and "ymm" in operands and op not in AVX1_YMM_EXCEPTIONS:
            reason = "AVX2 integer YMM"
        if reason:
            rejected.append(dict(address=address, instruction=op, operands=operands, reason=reason))
    if not count:
        raise ValueError("no executable instructions were decoded")
    return dict(binary=str(path), decoded_instructions=count, forbidden=rejected, passed=not rejected)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path, nargs="+")
    parser.add_argument("--objdump", default="objdump")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    records = [audit(path, args.objdump) for path in args.binary]
    result = dict(schema_version=1, gate="Jaguar-host-ISA", provenance="lab-static-audit", binaries=records, passed=all(r["passed"] for r in records))
    encoded = json.dumps(result, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(encoded)
    print(encoded, end="")
    return 0 if result["passed"] else 10

if __name__ == "__main__":
    raise SystemExit(main())
