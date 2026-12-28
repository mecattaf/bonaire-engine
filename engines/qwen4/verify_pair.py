# SPDX-License-Identifier: GPL-3.0-only
"""Greedy one-token speculation, with an explicit target state transaction.

For a pair [confirmed token, proposed next token], the first position is
unconditional. The second may be rejected. Cache entries are immutable
weights and may survive rejection. Sequence state is private to the graph.
A HIP exception invalidates the run and its graph must be discarded.
"""

import argparse
import ctypes as c
import hashlib
import json
from pathlib import Path

import numpy as np

from engines.qwen4 import pack, qwen_twin
from engines.qwen4.draft import Draft
from engines.qwen4.graph import Graph, CONTEXT, MODULES, plus
from references.loyal_gpu.device import Device

ROW = 8192 * 4
JOURNAL = 2048 + 4096 + 32


class PairGraph(Graph):
    def copy(self, dst, src, nbytes):
        self.d.hip.call("hipMemcpyAsync", dst, src, c.c_size_t(nbytes), 3, self.d.hip.stream)

    def back_up(self, second):
        # The second QKV or PLE convolution can replace only one ring slot.
        # Save that slot before either update. The two slots always differ.
        overwritten = []
        for layer in self.recurrent:
            ring = self.buf(("conv", layer), 3 * 8192)
            overwritten.append(plus(ring, second % 3 * ROW))
        ring = self.buf("ple history", 9 * 8192)
        overwritten.append(plus(ring, ((second % 3) * 3 + second // 3 % 3) * ROW))
        backup = self.buf("ring backup", len(overwritten) * 8192)
        restore = []
        for i, original in enumerate(overwritten):
            saved = plus(backup, i * ROW)
            self.copy(saved, original, ROW)
            restore.append((original, saved))
        return restore

    def pair(self, token, proposal, *, known=False, output=True):
        first = self.pos
        if first + 1 >= CONTEXT:
            raise ValueError("pair would exceed context")
        d = self.d
        xs = [self.buf("pair first", 8192), self.x]
        for key, t in zip(("pair first", "x"), (token, proposal)):
            d.write((self.label, key), np.tile(self.embedding(t), 4))
        restore = [] if known else self.back_up(first + 1)
        histories = [self.history[-2:] + [token], self.history[-1:] + [token, proposal]]
        routes = [[], []]
        for layer in range(40):
            if layer == 1:
                for i in range(2):
                    self.pos, self.history, self.x = first + i, histories[i], xs[i]
                    self.ple()
            if layer in self.recurrent:
                w, codec = self.recurrent[layer]
                state = self.buf(("delta", layer), 32 * 128 * 128)
                history = self.buf(("conv", layer), 3 * 8192)
                journal = None if known else self.buf(("journal", layer), JOURNAL)
                qwen_twin.launch_pair(d, w, codec, xs[0], xs[1], state, history, first % 3, journal)
            else:
                for i in range(2):
                    self.pos, self.x = first + i, xs[i]
                    self.attention(layer, self.cs())
            for i in range(2):
                self.pos, self.x = first + i, xs[i]
                routes[i].append(self.ffn(layer))

        self.x = xs[0]
        left = None if known else self.head()
        self.x = xs[1]
        accepted = known or int(left.argmax()) == proposal
        if accepted:
            if not known:
                for layer in self.recurrent:
                    state = self.buf(("delta", layer), 32 * 128 * 128)
                    d.launch("qwen4_accept", 4096, state, self.buf(("journal", layer), JOURNAL))
            right = self.head() if output or not known else None
        else:
            for dst, src in restore:
                self.copy(dst, src, ROW)
            self.copy(xs[1], xs[0], ROW)
            # K/V and complete index keys beyond the live frontier are never
            # read before being overwritten. The rejected tail slot likewise
            # gets overwritten before its complete group can contribute.
            for index in self.index.values():
                if index.count != first + 2:
                    raise ValueError("inconsistent index")
                index.count = first + 1
            right = None
        self.pos = first + 1 + int(accepted)
        self.history = histories[int(accepted)]
        return left, right, np.array(routes), xs[0]


def run_pair(main, draft, tokens, expected, ordered, force):
    def counts():
        return {
            f"{g.label}-{s}": dict(p.counters) for g in (main, draft) for s, p in g.pool.items()
        }

    def check(pos, route, draft_ids):
        if not np.array_equal(np.vstack([route, draft_ids]), ordered[pos]):
            raise ValueError(f"route mismatch at {pos}")

    n = len(tokens)
    target = expected["output"]
    d = main.d
    for pos, t in enumerate(tokens):
        dr, _ = draft.step(t, main.x, head=False)
        r, logits, _ = main.append(t, head=pos == n - 1)
        check(pos, r, dr)
    if int(logits.argmax()) != target[0]:
        raise ValueError("different prompt logits winner")
    output = [target[0]]
    decisions = []
    before = counts()
    d.launches.clear()

    def emit(scores):
        row = expected["rows"][len(output) - 1]
        digest = hashlib.sha256(scores.tobytes()).hexdigest()
        if int(scores.argmax()) != row["target"] or digest != row["logits_sha256"]:
            raise ValueError(f"target logits diverged at {len(output)}")
        output.append(row["target"])

    while len(output) < len(target):
        pos = main.pos
        if draft.pos != pos:
            raise ValueError("draft frontier drift")
        dr, proposal = draft.step(output[-1], main.x)
        candidate = int(proposal.argmax())
        if candidate != expected["rows"][len(output) - 1]["proposal"]:
            raise ValueError(f"draft diverged at {len(output)}")
        if len(target) - len(output) == 1 or main.pos == CONTEXT - 1:
            r, logits, _ = main.append(output[-1])
            check(pos, r, dr)
            emit(logits)
            break
        if force:
            # Test only. The serial comparison is never used for ordinary proposals.
            candidate = (target[len(output)] + 1) % 248320
        left, right, routes, h0 = main.pair(output[-1], candidate)
        check(pos, routes[0], dr)
        emit(left)
        if right is not None:
            dr1, _ = draft.step(candidate, h0, head=False)
            check(pos + 1, routes[1], dr1)
            emit(right)
        decisions.append(dict(pos=pos, proposal=candidate, accepted=right is not None))
    if output != target:
        raise ValueError("output mismatch")
    return dict(
        positions=main.pos,
        prompt=n,
        generated=len(output),
        verified_logits=len(output) - 1,
        forced_reject=force,
        decision_count=len(decisions),
        accepted=sum(x["accepted"] for x in decisions),
        decisions=decisions,
        after_prompt=before,
        total=counts(),
        feedback_launches=dict(d.launches),
        memory_bytes=sum(n for ptr, n in d.buffers.values()),
        bitwise_target_logits=True,
        committed_route_ids_equal=True,
    )


def run(args):
    with (args.models / "main.bq4").open("rb") as f, (args.models / "draft.bq4").open("rb") as m:
        layout = pack.admit(f, "main")
        md = pack.admit(m, "draft")
        expected = json.loads(args.reference.read_text())
        if layout.pin.sha256 != expected["main"] or md.pin.sha256 != expected["draft"]:
            raise ValueError("model or reference mismatch")
        d = Device(args.modules, None)
        try:
            for mod in MODULES + [("qwen-mtp", "draft.cl"), ("qwen-twin", "twin.cl")]:
                d.load(*mod)
            main = PairGraph(d, f, layout, expected["slots"])
            draft = Draft(main, m, md, expected["draft_slots"])
            tokens = np.loadtxt(args.tokens, dtype=int, ndmin=1).tolist()[: expected["prompt"]]
            routes = np.fromfile(args.routes, "u1").reshape(-1, 41, 8)
            result = run_pair(main, draft, tokens, expected, routes, args.force_reject)
            return dict(
                device=d.hip.name,
                console_qualified=False,
                modules=d.hashes,
                main=layout.pin.sha256,
                draft=md.pin.sha256,
                **result,
            )
        finally:
            d.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("models", type=Path)
    ap.add_argument("tokens", type=Path)
    ap.add_argument("reference", type=Path)
    ap.add_argument("routes", type=Path)
    ap.add_argument("--force-reject", action="store_true")
    ap.add_argument("--modules", type=Path, default=Path("lab"))
    print(json.dumps(run(ap.parse_args()), indent=2))
