#!/usr/bin/env python3
"""Generate control-only C facts from the pinned PKRN sidecar.

No inference or compiler runs. The generated table binds a static family recipe;
it is not a runtime provider registry. Regenerate after deliberate manifest edits.
"""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

def c(value): return json.dumps(value)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest", type=Path, default=ROOT / "kernels/garlic-control/manifest.json")
    p.add_argument("--out", type=Path, default=Path(__file__).with_name("control_manifest.h"))
    args = p.parse_args()
    raw = args.manifest.read_bytes()
    obj = json.loads(raw)
    if obj["bundle_sha256"] != "5e06cd28a07f37ed858bf77c9e1feee079a5d5cf8f953f93c053a62cee8e20fa":
        raise SystemExit("control facts require the canonical unchanged bundle")
    lines = ["/* SPDX-License-Identifier: GPL-3.0-only",
             " * Generated from canonical Garlic-control manifest; do not hand-edit.",
             " * Original compiler identity remains unknown. Recovered argument schemas",
             " * identify unchanged-source clang21.1.8 metadata, not a binary rebuild claim.",
             " */", "#ifndef BQ_CONTROL_MANIFEST_H", "#define BQ_CONTROL_MANIFEST_H",
             '#define BQ_MANIFEST_SHA256 "' + hashlib.sha256(raw).hexdigest() + '"',
             "typedef struct { const char *symbol,*spec,*interface_name;",
             " uint32_t entry,rsrc1,rsrc2,user_sgprs,kernarg_sgpr,kernarg_bytes,lds_bytes,scratch_bytes,local[3]; } bq_kernel_fact;",
             "static const bq_kernel_fact bq_kernel_facts[] = {"]
    for k in obj["kernels"]:
        spec = ""
        for arg in k["kernarg_schema"]:
            if arg["value_kind"] == "global_buffer": kind = "p"
            elif arg["size"] == 8: kind = "q"
            elif arg["size"] == 4: kind = "f" if arg["type_name"] == "float" else "u"
            else: raise ValueError("unsupported control argument " + repr(arg))
            spec += kind
        if len(spec) > 16: raise ValueError("control argument count exceeds engine limit")
        values = [k[n] for n in ("entry_offset", "rsrc1", "rsrc2", "user_sgprs", "kernarg_sgpr", "kernarg_size", "lds_allocation_bytes", "scratch_bytes")]
        local = ",".join(str(v) for v in k["local_dims"])
        lines.append(" {" + ",".join([c(k["name"]), c(spec), c(k["interface"])] + [str(v) + "u" for v in values]) + ",{" + local + "}},")
    lines += ["};", "#endif", ""]
    args.out.write_text("\n".join(lines))

if __name__ == "__main__": main()
