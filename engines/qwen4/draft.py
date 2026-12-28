# SPDX-License-Identifier: GPL-3.0-only
"""Greedy MTP measurements with the main model doing every verification.

The head receives the prior uncollapsed target residual and the current
token, zero history initially. The proposed next ID never mutates the
target state in this serial control. No speedup is implied.
"""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from engines.qwen4 import pack
from engines.qwen4.graph import Graph, HEAD, MODULES, CONTEXT, plus
from engines.qwen4.vocab import EOG
from references.loyal_gpu.device import Device


class Draft(Graph):
    def __init__(self, main, file, layout, capacity):
        super().__init__(
            main.d, file, layout, capacity, label="draft", shared_output=main.weights[HEAD]
        )

    def step(self, token, hidden, *, head=True):
        if self.pos >= CONTEXT:
            raise ValueError("draft context exceeded")
        d = self.d
        p = "blk.40.nextn."
        embed = d.write("draft embedding", self.embedding(token))
        joined = self.buf("eh", 4 * 4096)
        d.launch(
            "qwen4_draft_input",
            2,
            embed,
            hidden,
            self.weights[p + "enorm.weight"],
            self.weights[p + "hnorm.weight"],
            joined,
        )
        for i in range(4):
            d.launch(
                "q4k_mv",
                2048,
                self.weights[p + "eh_proj.weight"],
                plus(joined, i * 4096 * 4),
                plus(self.x, i * 2048 * 4),
                2048,
                4096,
            )
        self.attention(40, self.cs())
        ids = self.ffn(40)
        self.pos += 1
        if not head:
            return ids, None
        h, _ = self.block(p + "hc_head_", final=True)
        self.mv(HEAD, h, "scores")
        scores = d.read((self.label, "scores"))
        if not np.isfinite(scores).all():
            raise ValueError("invalid draft logits")
        return ids, scores


def serial(main, draft, tokens, steps, path):
    if not tokens or steps <= 0 or len(tokens) + steps - 1 > CONTEXT:
        raise ValueError("prompt and output length")
    rows = []
    output = []
    warming = True
    stats = {}

    def totals():
        return {
            f"{g.label}-{size}": dict(pool.counters)
            for g in (main, draft)
            for size, pool in g.pool.items()
        }

    for pos in range(len(tokens) + steps - 1):
        token = tokens[pos] if pos < len(tokens) else output[-1]
        if pos == len(tokens):
            stats["after_prompt"] = totals()
            warming = False
        # The prior residual remains in main.x until the next target embedding.
        dr, proposed = draft.step(token, main.x, head=not warming)
        route, logits, _ = main.append(token, head=pos >= len(tokens) - 1)
        if logits is not None:
            output.append(int(logits.argmax()))
        path.write(route.tobytes() + dr.tobytes())
        if proposed is not None:
            got = output[-1]
            rows.append(
                dict(
                    pos=pos,
                    proposal=int(proposed.argmax()),
                    target=got,
                    rank=1 + int(np.sum(proposed > proposed[got])),
                    logits_sha256=hashlib.sha256(logits.tobytes()).hexdigest(),
                )
            )
        if output and output[-1] in EOG:
            break
    stats["total"] = totals()
    attempts, accepted = 0, 0
    i = 0
    # The last unpaired position is scalar and has no proposal to verify.
    while i + 1 < len(rows):
        attempts += 1
        hit = rows[i]["proposal"] == rows[i]["target"]
        accepted += int(hit)
        i += 1 + int(hit)
    return dict(
        prompt=len(tokens),
        generated=len(output),
        output=output,
        proposals=len(rows),
        matches=sum(r["rank"] == 1 and r["proposal"] == r["target"] for r in rows),
        replay_attempts=attempts,
        replay_hits=accepted,
        counts=stats,
        rows=rows,
    )


def run(args):
    with (args.models / "main.bq4").open("rb") as f, (args.models / "draft.bq4").open("rb") as m:
        layout = pack.admit(f, "main")
        md = pack.admit(m, "draft")
        d = Device(args.modules, None)
        try:
            for mod in MODULES + [("qwen-mtp", "draft.cl")]:
                d.load(*mod)
            main = Graph(d, f, layout, args.slots)
            draft = Draft(main, m, md, args.draft_slots)
            tokens = np.loadtxt(args.tokens, dtype=int, ndmin=1).tolist()
            if args.prompt and not 1 <= args.prompt <= len(tokens):
                raise ValueError("missing tokens")
            with args.routes.open("xb") as path:
                report = serial(main, draft, tokens[: args.prompt], args.steps, path)
            return dict(
                device=d.hip.name,
                console_qualified=False,
                serial=True,
                modules=d.hashes,
                main=layout.pin.sha256,
                draft=md.pin.sha256,
                slots=args.slots,
                draft_slots=args.draft_slots,
                launches=dict(d.launches),
                memory_bytes=sum(n for ptr, n in d.buffers.values()),
                **report,
            )
        finally:
            d.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("models", type=Path)
    ap.add_argument("tokens", type=Path)
    ap.add_argument("routes", type=Path)
    ap.add_argument("--prompt", type=int)
    ap.add_argument("--steps", type=int, default=16)
    ap.add_argument("--modules", type=Path, default=Path("lab"))
    ap.add_argument("--slots", type=int, default=224)
    ap.add_argument("--draft-slots", type=int, default=32)
    print(json.dumps(run(ap.parse_args()), indent=2))
