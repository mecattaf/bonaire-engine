# SPDX-License-Identifier: GPL-3.0-only
"""Separate full-graph challenge tests, including open-loop generation."""

import argparse
import json
from pathlib import Path
import numpy as np
import probe_routing as rp
from engines.loyal.engram import ROWS, GROUP, PAGES
from references.loyal_trace import ngram_ids, BASE

original = rp.drop


def modes(mode, cold, prob, layer):
    missing = np.flatnonzero(cold)
    if mode.startswith("top"):
        return missing[missing >= int(mode[3:])].tolist()
    if mode.startswith("band"):
        return missing.tolist() if layer // 8 == int(mode[4:]) else []
    if mode.startswith("protect"):
        return missing.tolist() if layer // 8 != int(mode[7:]) else []
    return original(mode, cold, prob, layer)


def page_counts(d, tokens, n):
    stem = BASE + "layers.1.ple.ple_embedding."
    rows = ngram_ids(
        tokens,
        *(
            d.dense.get(stem + k)
            for k in ("layer_multipliers", "ngram_heads_vocab_sizes", "ngram_heads_offsets")
        ),
    )
    pages = (rows // ROWS) * PAGES + (rows % ROWS) // GROUP
    return dict(
        calls=sum(len(set(s)) for s in pages[n:]),
        additional_unique_pages=len(set(pages[n:].ravel()) - set(pages[:n].ravel())),
        additional_unique_rows=len(set(rows[n:].ravel()) - set(rows[:n].ravel())),
    )


def run(args, case):
    path = args.root / "native" / f"{case}.u32"
    tokens = np.fromfile(path, dtype="<u4").tolist()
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
            prompt_digest=rp.digest(path),
            prompt_tokens=len(tokens),
            prefill=p.traffic(),
            seed=int(seed.argmax()),
            results=[],
            console_qualified=False,
            routing_sha256=rp.digest(Path(rp.__file__)),
            study_sha256=rp.digest(Path(__file__)),
        )
        base = None
        outputs = None
        for kind in args.modes:
            free = kind.startswith("free-")
            mode = kind[5:] if free else kind
            if base is not None:
                p.reset()
            record, logits = p.run(mode, seed, None if free else base, args.steps)
            generated = [int(seed.argmax())] + [e["got"] for e in record["details"]]
            if base is None:
                base = logits
                outputs = generated
            if free or mode == "exact":
                record["output"] = generated
                record["first_difference"] = next(
                    (i for i, (left, r) in enumerate(zip(outputs, generated)) if left != r), None
                )
                record["page_counts"] = page_counts(d, tokens + generated[:-1], len(tokens))
            if free:
                for k in ("kl", "top1", "regret", "details"):
                    del record[k]
            if mode == "exact-repeat":
                rp.require(
                    base.tobytes() == logits.tobytes()
                    and record["routes_sha256"] == report["results"][0]["routes_sha256"]
                    and record["counters"] == report["results"][0]["counters"],
                    "checkpoint replay mismatch",
                )
                report["validated_restore"] = True
            record["mode"] = kind
            report["results"].append(record)
            print(
                case,
                kind,
                record.get("top1"),
                record.get("first_difference"),
                record.get("kl"),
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
    parser.add_argument("--cases", nargs="+", default=["review", "coding"])
    parser.add_argument("--steps", type=int, default=63)
    parser.add_argument(
        "--modes",
        nargs="+",
        default=[
            "exact",
            "free-cold0",
            "free-mass12",
            "top1",
            "top2",
            "top3",
            "free-top1",
            "band0",
            "band1",
            "band2",
            "band3",
            "band4",
            "exact-repeat",
        ],
    )
    args = parser.parse_args()
    rp.require(args.modes[0] == "exact" and args.modes[-1] == "exact-repeat", "need exact controls")
    rp.require(
        1 <= args.steps <= 256
        and all(c in ("coding", "review", "role-implement", "role-design") for c in args.cases),
        "inputs",
    )
    args.out.mkdir()
    rp.check_pups(args.root)
    rp.verify(args.root / "source")
    rp.drop = modes
    for case in args.cases:
        run(args, case)
