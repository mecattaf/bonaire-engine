# SPDX-License-Identifier: GPL-3.0-only
"""Standalone text smoke tests using only the verified packed pair.

No traces, reference outputs, model service, or pre-tokenized inputs.
The test cases are raw text. Only the chat examples include template markers.
This HIP harness has no PS4 device, governor, CLI or boot integration.
"""

import argparse
from contextlib import ExitStack
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
import socket

from engines.qwen4 import integrity
from engines.qwen4.draft import Draft
from engines.qwen4.graph import MODULES, CONTEXT
from engines.qwen4.residency import Exclusive
from engines.qwen4.verify_pair import PairGraph
from engines.qwen4.vocab import EOG, Vocab
from references.loyal_gpu.device import Device

PROMPTS = {
    "paris": "The capital of France is",
    "code": "<|im_start|>user\nWrite a Python function that merges two sorted sequences without allocating temporary lists. Include a short example.<|im_end|>\n<|im_start|>assistant\n",
    "chat": "<|im_start|>user\nExplain why tides occur twice a day to a curious ten-year-old. Use one simple analogy.<|im_end|>\n<|im_start|>assistant\n",
    "odd": "The first five prime numbers are",
    "reset": "A short test.\n<|endoftext|>\nOne plus one equals",
}


def generate(g, draft, tokens, length):
    if not tokens or length < 1 or len(tokens) + length - 1 > CONTEXT:
        raise ValueError("bad prompt size")
    for pos in range(0, len(tokens), 2):
        t = tokens[pos]
        draft.step(t, g.x, head=False)
        if pos + 1 < len(tokens):
            second = tokens[pos + 1]
            _, scores, _, h0 = g.pair(t, second, known=True, output=pos + 2 == len(tokens))
            draft.step(second, h0, head=False)
        else:
            _, scores, _ = g.append(t)
    output = [int(scores.argmax())]
    proposals, accepted = 0, 0
    while len(output) < length and output[-1] not in EOG:
        if draft.pos != g.pos:
            raise ValueError("inconsistent initial state")
        if len(output) + 1 == length:
            _, scores, _ = g.append(output[-1])
            output.append(int(scores.argmax()))
            break
        _, guess = draft.step(output[-1], g.x)
        candidate = int(guess.argmax())
        left, right, _, first = g.pair(output[-1], candidate)
        proposals += 1
        output.append(int(left.argmax()))
        if right is not None and output[-1] not in EOG:
            accepted += 1
            draft.step(candidate, first, head=False)
            output.append(int(right.argmax()))
    return output, proposals, accepted


def trial(folder, modules, vocab_tool, case, length):
    devices = [name for _, name in socket.if_nameindex()]
    if devices != ["lo"]:
        raise ValueError("require an isolated network namespace")
    with ExitStack() as stack:

        def model(name):
            path = folder / (name + ".bq4")
            f = stack.enter_context(path.open("rb"))
            catalog = stack.enter_context(Path(str(path) + ".index").open("rb"))
            return f, integrity.Indexed(f.fileno(), name, catalog)

        f, main = model("main")
        m, head = model("draft")
        vocab = Vocab(vocab_tool, f)
        prompt = PROMPTS[case]
        tokens = vocab.encode(prompt)
        if vocab.decode(tokens) != prompt.encode():
            raise ValueError("prompt roundtrip")
        d = Device(modules, None)
        stack.callback(d.close)
        for mod in MODULES + [("qwen-mtp", "draft.cl"), ("qwen-twin", "twin.cl")]:
            d.load(*mod)
        g = PairGraph(d, f, main, 224, pool=partial(Exclusive, host=552, half_life=8))
        draft = Draft(g, m, head, 32)
        initial = [layout.read_bytes for layout in (main, head)]
        output, proposals, accepted = generate(g, draft, tokens, length)
        raw = vocab.decode(output)
        return dict(
            case=case,
            device=d.hip.name,
            console_qualified=False,
            interfaces=devices,
            packed_sha256=integrity.pack.CANONICAL,
            catalog_sha256=integrity.ROOTS,
            dense_reads=initial,
            checked_reads=[layout.read_bytes for layout in (main, head)],
            host_capacity_bytes=552 * sum(g.pool),
            device_bytes=sum(n for ptr, n in d.buffers.values()),
            prompt=tokens,
            output=output,
            generated=len(output),
            attempts=proposals,
            accepted=accepted,
            answer_sha256=sha256(raw).hexdigest(),
            answer=raw.decode(errors="replace") if case == "paris" else None,
            weights={
                f"{a.label}-{stride}": dict(pool.counters)
                for a in (g, draft)
                for stride, pool in a.pool.items()
            },
            modules=d.hashes,
        )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("models", type=Path)
    ap.add_argument("case", choices=PROMPTS)
    ap.add_argument("--modules", type=Path, default=Path("lab"))
    ap.add_argument("--vocab", type=Path, default=Path("vocab"))
    ap.add_argument("--steps", type=int, default=16)
    args = ap.parse_args()
    print(json.dumps(trial(args.models, args.modules, args.vocab, args.case, args.steps), indent=2))
