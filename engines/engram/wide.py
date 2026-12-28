# SPDX-License-Identifier: GPL-3.0-only
"""Separate, wider planner on pre-existing token traces. No hidden-state prediction."""

import argparse
import json
from pathlib import Path
import struct
from engines.engram.bench import PUPS, MAIN, bind, checked, trial


def run(args):
    with checked(args.pups / "pages/engram.bin", PUPS):
        pass
    cases = {
        "repetitive": args.pups / "stripe" / "16320.u32",
        "code": args.pups / "code-tests" / "5.u32",
    }
    out = {
        "console_qualified": False,
        "scope": "Identical input ID streams on both formats. These are storage traces, not generations.",
        "network": [
            line.split(":")[0].strip()
            for line in Path("/proc/net/dev").read_text().splitlines()[2:]
        ],
    }
    if out["network"] != ["lo"]:
        raise ValueError("run inside an offline network namespace")
    normal = bind(args.normal)
    wide = bind(args.wide)
    with checked(args.qwen / "models/main.bq4", MAIN) as f:
        for name, path in cases.items():
            raw = path.read_bytes()
            ids = list(struct.unpack("<%dI" % (len(raw) // 4), raw))
            for flavor in ("pups", "qwen"):
                key = flavor + "-" + name
                out[key] = []
                expected = {}
                for width in (64, 1024, 16384):
                    r = trial(
                        normal if width == 64 else wide,
                        args.pups / "pages" if flavor == "pups" else None,
                        f if flavor == "qwen" else None,
                        {key: (ids, [])},
                        1,
                        4,
                        width,
                        expected,
                    )
                    r["active_output_bytes"] = min(width, len(ids)) * (
                        512 if flavor == "pups" else 1408
                    )
                    out[key].append(r)
                    args.output.write_text(json.dumps(out, indent=2) + "\n")
                    print(key, width, r["runs"][key]["prompt"]["pages"], flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for key in ("normal", "wide", "qwen", "pups", "output"):
        ap.add_argument(key, type=Path)
    run(ap.parse_args())
