# SPDX-License-Identifier: GPL-3.0-only
"""Greedy scored continuations on three short prompts, after selecting thresholds."""

import argparse
import json
from pathlib import Path
import re
import numpy as np
from tokenizers import Tokenizer
from ablate import modes, page_counts
import probe_routing as rp

QUIZ = {
    "capitals": (
        "List the capital cities of these countries in order. Separate with commas and write only the cities. France, Canada, Egypt, Japan, Italy, Portugal, Australia, Spain, Thailand, Kenya, Germany, Norway.",
        "Paris Ottawa Cairo Tokyo Rome Lisbon Canberra Madrid Bangkok Nairobi Berlin Oslo".split(),
    ),
    "squares": (
        "Give the squares of all integers from 11 through 25 inclusive, in ascending input order. Return only the numbers separated by commas.",
        [str(i * i) for i in range(11, 26)],
    ),
    "filter": (
        "Keep only the words beginning with the letter b. Keep their original order and repetitions. Return just a comma-separated list. apple blue cup ball dark bread bell piano bone sand bad book blue crown bravo alike banana cone boat",
        "blue ball bread bell bone bad book blue bravo banana boat".split(),
    ),
}
STOP = {248044, 248046}


def greedy(p, mode, seed, tokenizer, tokens, target):
    p.prefill = False
    p.mode = mode
    p.history = []
    start = p.traffic()
    generated = [int(seed.argmax())]
    scores = []
    route = []
    for i in range(79):
        if generated[-1] in STOP:
            break
        ids, logits, _, _ = p.g.append(generated[-1])
        scores.append(logits)
        route.append(ids)
        generated.append(int(logits.argmax()))
    end = {k: v - start[k] for k, v in p.traffic().items()}
    rp.require(
        end["file"] == end["calls"] == end["verified"] == sum(x[1] for x in p.history), "accounting"
    )
    rp.require(end["gpu_reads"] == 0 and end["routes"] == 40 * len(scores), "transfer count")
    text = tokenizer.decode(generated, skip_special_tokens=True)
    words = re.findall(r"[A-Za-z]+|[0-9]+", text)
    ok = [left.lower() == right.lower() for left, right in zip(words, target)]
    return dict(
        mode=mode,
        output=generated,
        rendered=text,
        entries=len(target),
        stopped=generated[-1] in STOP,
        correct=sum(ok),
        exact=all(ok) and len(words) == len(target),
        counters=end,
        feedback=len(scores),
        pages=page_counts(p.d, tokens + generated[:-1], len(tokens)),
        logit_sha256=rp.trace_digest(np.asarray(scores)),
        route_sha256=rp.trace_digest(np.array(route, "u1")),
    )


def run(args, case, tokenizer):
    prompt, target = QUIZ[case]
    rendered = (
        "<|im_start|>system\nReasoning effort is set to off.<|im_end|>\n<|im_start|>user\n"
        + prompt
        + "<|im_end|>\n<|im_start|>assistant\n<think></think>"
    )
    tokens = tokenizer.encode(rendered, add_special_tokens=False).ids
    rp.require(
        tokenizer.decode(tokens, skip_special_tokens=False) == rendered, "tokenizer mismatch"
    )
    d = rp.Device(Path("lab"), rp.Dense(args.root / "source"))
    g = p = None
    try:
        g = rp.Graph(d, args.root / "bank", args.root / "pages", rp.GPU, rp.HOST, indexed=True)
        p = rp.Probe(g)
        for i, tok in enumerate(tokens):
            _, seed, _, _ = g.append(tok, head=i == len(tokens) - 1)
        p.save()
        print("prefill", case, len(tokens), p.traffic(), flush=True)
        report = dict(
            prompt=case,
            content=rendered,
            answer=target,
            prompt_tokens=len(tokens),
            prefill=p.traffic(),
            results=[],
            console_qualified=False,
            routing_sha256=rp.digest(Path(rp.__file__)),
            study_sha256=rp.digest(Path(__file__)),
        )
        for mode in ("exact", "cold0", "top1", "mass12", "mass20", "exact-repeat"):
            if mode != "exact":
                p.reset()
            record = greedy(p, mode, seed, tokenizer, tokens, target)
            if mode == "exact-repeat":
                reference = dict(report["results"][0], mode=mode)
                rp.require(record == reference, "non-reproducible state")
                report["validated_restore"] = True
            report["results"].append(record)
            print(
                case,
                mode,
                record["feedback"],
                record["correct"],
                record["exact"],
                record["counters"]["file"],
                flush=True,
            )
            out = args.out / f"{case}.json"
            out.write_text(json.dumps(report, indent=2) + "\n")
    finally:
        if p:
            p.close()
        if g:
            g.close()
        d.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    args.out.mkdir()
    rp.check_pups(args.root)
    rp.verify(args.root / "source")
    rp.drop = modes
    tokenizer = Tokenizer.from_file(str(args.root / "source/tokenizer.json"))
    for case in QUIZ:
        run(args, case, tokenizer)
