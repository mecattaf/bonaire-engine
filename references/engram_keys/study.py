# SPDX-License-Identifier: GPL-3.0-only
"""Read-only collision and exact-key coverage. No model changes or inference."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import socket

from engines.common.local_files import require_regular_local
from engines.qwen4.graph import MULT, SIZES, OFFSETS
from engines.qwen4.vocab import Vocab
from references.loyal_calculator import pinned, TEMPLATE, TOK
from references.loyal_dialect import metadata
from references.loyal_trace import EOS, ngram_ids
from .panel import digest, panel

PANEL = "47b5b90acfa750c8c726981e2f26cd519cf19d374928024efa307dd1378b1700"


def suffix(ids, pos, k):
    return (
        tuple(ids[pos - k + 1 : pos + 1])
        if pos >= k - 1 and EOS not in ids[pos - k + 1 : pos]
        else ()
    )


def addresses(ids):
    rows = ngram_ids(ids, MULT, SIZES, OFFSETS)
    for pos, row in enumerate(rows):
        for head, r in enumerate(row):
            k = 2 + head // 8
            key = suffix(ids, pos, k)
            if key:
                yield pos, int(r), key


def classify(matches, goal):
    return (
        ("both" if len(matches) > 1 else "target")
        if goal in matches
        else ("other" if matches else "none")
    )


def prepare(folder, vocab):
    from jinja2 import Environment
    from tokenizers import Tokenizer

    for name in ("SHA256SUMS", "small.safetensors", "chat_template.jinja", "tokenizer.json"):
        with (folder / name).open("rb") as f:
            require_regular_local(f.fileno())
    _, params = metadata(folder)
    if any(a.tolist() != b.tolist() for a, b in zip(params, (MULT, SIZES, OFFSETS), strict=True)):
        raise ValueError("lookup tables use different addressing")
    render = Environment().from_string(pinned(folder / "chat_template.jinja", TEMPLATE)).render
    tok = Tokenizer.from_str(pinned(folder / "tokenizer.json", TOK))
    if digest() != PANEL:
        raise ValueError("panel differs")
    rows = []
    for case in panel():
        text = render(
            messages=[dict(role="user", content=case["text"])],
            tools=[],
            enable_thinking=False,
            add_generation_prompt=True,
        )
        end = text.index(case["entity"]) + len(case["entity"])
        encoded = tok.encode(text, add_special_tokens=False)
        (final,) = [i for i, (left, r) in enumerate(encoded.offsets) if left < end <= r]
        if encoded.offsets[final][1] != end:
            raise ValueError("subject split")
        if encoded.ids != vocab.encode(text):
            raise ValueError("tokenizer disagreement")
        rows.append(dict(**case, ids=encoded.ids, anchor=final))
    return rows


def restored(saved, request, stored_ids, prefix):
    """Only for this simulation. The base model, tokenizer and state format are fixed."""
    return bool(saved) and saved == request and tuple(stored_ids) == tuple(prefix)


def revisions(queries, held):
    """Install a hypothetical correction set, then roll back. Never mutate a request."""
    counts = Counter()
    for record, row in zip(queries, held, strict=True):
        first = min(record["first"].values(), default=None)
        before = "base"
        enabled = "overlay"
        inflight = before
        ids = row["ids"]
        if first is not None:
            counts["affected_queries"] += 1
        for n in range(1, len(ids) + 1):
            prefix = ids[:n]
            counts["snapshots"] += 1
            if first is not None and first < n:
                counts["includes_match"] += 1
            counts["upgrade_rejected"] += not restored(before, enabled, prefix, prefix)
            counts["inflight_accepted"] += restored(before, inflight, prefix, prefix)
            counts["rollback_rejected_new"] += not restored(enabled, before, prefix, prefix)
            counts["rollback_accepted_old"] += restored(before, before, prefix, prefix)
    return dict(counts)


def study(rows):
    index = defaultdict(set)
    physical = defaultdict(set)
    held = []
    for row in rows:
        ids, n = row["ids"], row["anchor"]
        if row["mode"] not in ("map1", "map2"):
            held.append(row)
            continue
        for k in (2, 3, 4):
            key = suffix(ids, n, k)
            if not key:
                raise ValueError("bad anchor")
            index[key].add(row["fact"])
        for pos, r, key in addresses(ids):
            if pos == n:
                physical[r].add(key)
    counts = Counter()
    for row in held:
        for pos, r, key in addresses(row["ids"]):
            if r in physical:
                counts["same_tuple" if key in physical[r] else "other_tuple"] += 1
    summary = {}
    for lengths in [(2,), (3,), (4,), (2, 3), (2, 3, 4)]:
        keys = {k: f for k, f in index.items() if len(k) in lengths}
        for unique in (False, True):
            name = "+".join(map(str, lengths)) + ("-unique" if unique else "")
            records = []
            stats = defaultdict(Counter)
            for row in held:
                hits = set()
                first = {}
                for pos in range(len(row["ids"])):
                    for k in lengths:
                        values = keys.get(suffix(row["ids"], pos, k), ())
                        if unique and len(values) != 1:
                            continue
                        for fact in values:
                            hits.add(fact)
                            first.setdefault(fact, pos)
                mode = row["mode"]
                goal = row["fact"] if row["answer"] else None
                label = classify(hits, goal)
                stats[mode][label] += 1
                records.append(dict(mode=mode, fact=row["fact"], first=first, classification=label))
            summary[name] = dict(
                keys=sum(not unique or len(v) == 1 for v in keys.values()),
                ambiguous=sum(len(v) > 1 for v in keys.values()),
                stats=dict(stats),
                queries=records,
                revision_simulation=revisions(records, held),
            )
    return dict(panel_sha256=PANEL, inputs=rows, physical_matches=dict(counts), trials=summary)


def run(args):
    if [n for i, n in socket.if_nameindex()] != ["lo"]:
        raise ValueError("offline test only")
    with args.main.open("rb") as f:
        require_regular_local(f.fileno())
        rows = prepare(args.pups, Vocab(args.vocab, f))
    return study(rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("pups", "main", "vocab"):
        p.add_argument(key, type=Path)
    print(json.dumps(run(p.parse_args()), indent=2))
