# SPDX-License-Identifier: GPL-3.0-only
"""Change only residency. Check every committed route and every feedback logit."""

import argparse
from functools import partial
import json
from pathlib import Path
import tempfile

import numpy as np

from engines.qwen4 import pack
from engines.qwen4.draft import Draft, serial
from engines.qwen4.graph import MODULES
from engines.qwen4.verify_pair import PairGraph, run_pair
from engines.qwen4.residency import Exclusive
from references.loyal_gpu.device import Device


def run(args):
    with (args.models / "main.bq4").open("rb") as f, (args.models / "draft.bq4").open("rb") as m:
        layout = pack.admit(f, "main")
        md = pack.admit(m, "draft")
        for name in args.names:
            expected = json.loads(Path(name + "-mtp.json").read_text())
            n = expected["prompt"]
            tokens = np.loadtxt(Path(name) / "tokens.txt", dtype=int, ndmin=1).tolist()[:n]
            routes = np.fromfile(name + "-mtp.u8", "u1").reshape(-1, 41, 8)
            for paired in (False, True):
                d = Device(args.modules, None)
                try:
                    for mod in MODULES + [("qwen-mtp", "draft.cl"), ("qwen-twin", "twin.cl")]:
                        d.load(*mod)
                    factory = partial(Exclusive, host=args.host, half_life=args.half_life)
                    main = PairGraph(d, f, layout, expected["slots"], pool=factory)
                    draft = Draft(main, m, md, expected["draft_slots"])
                    if paired:
                        result = run_pair(main, draft, tokens, expected, routes, False)
                    else:
                        with tempfile.TemporaryFile() as out:
                            result = serial(main, draft, tokens, expected["generated"], out)
                            out.seek(0)
                            if out.read() != routes.tobytes() or result["rows"] != expected["rows"]:
                                raise ValueError("serial model changed")
                        if result["output"] != expected["output"]:
                            raise ValueError("different generated IDs")
                        result["bitwise_target_logits"] = True
                        result["committed_route_ids_equal"] = True
                    report = dict(
                        name=name,
                        paired=paired,
                        host=args.host,
                        gpu=expected["slots"],
                        half_life=args.half_life,
                        host_bytes=args.host * sum(main.pool),
                        gpu_bytes=sum(n for ptr, n in d.buffers.values()),
                        console_qualified=False,
                        result=result,
                    )
                    path = args.out / (name + ("-pair" if paired else "-serial") + ".json")
                    path.write_text(json.dumps(report, indent=2) + "\n")
                    print(path, flush=True)
                finally:
                    d.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("models", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("names", nargs="+")
    ap.add_argument("--host", type=int, default=552)
    ap.add_argument("--half-life", type=int, default=8)
    ap.add_argument("--modules", type=Path, default=Path("lab"))
    args = ap.parse_args()
    args.out.mkdir()
    run(args)
