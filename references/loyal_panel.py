"""Factor prompt wording and answer position, without training or prompting with the key."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import subprocess
import tempfile

from references.loyal_choices import CASES, ROLES, select, task


def analyze(rows):
    selected, correct, any_correct, total = 0, 0, 0, 0
    unanimous_wrong = 0
    for votes in rows:
        if len(votes) != 4:
            raise ValueError("incomplete group")
        winner = select(votes)
        selected += winner is not None
        correct += winner == 0
        any_correct += 0 in votes
        unanimous_wrong += len(set(votes)) == 1 and votes[0] not in (0, None)
        total += 1
    return dict(groups=total, accepted=selected, correct=correct, any_correct=any_correct,
                unanimous_wrong=unanimous_wrong)


def evaluate(records):
    if len(records) != len(CASES)*16:
        raise ValueError("incomplete design")
    index = {(r["task"], r["lane"], r["rotation"]): r for r in records}
    if len(index) != len(records):
        raise ValueError("duplicate decision")
    for i, (name, _, _) in enumerate(CASES):
        for lane in range(4):
            for rotation in range(4):
                r = index.get((name,lane,rotation))
                if r is None or r["offset"] != task(i,lane,rotation)[1]:
                    raise ValueError("invalid design")
                logits = r["letter_logits"]
                if len(logits) != 4 or not all(map(math.isfinite, logits)):
                    raise ValueError("invalid decision logits")
                forced = (max(range(4),key=logits.__getitem__)+r["offset"]) % 4
                top = r["top"]
                greedy = (top-32+r["offset"]) % 4 if 32 <= top <= 35 else None
                if forced != r["forced"] or greedy != r["greedy"] or (greedy is not None and greedy != forced):
                    raise ValueError("answer order")
    report = {}
    for kind in ("greedy", "forced"):
        def get(name, lane, rotation):
            return index[name, lane, rotation][kind]

        names = [c[0] for c in CASES]
        report[kind] = dict(
            invalid=sum(r[kind] is None for r in records),
            correct=sum(r[kind] == 0 for r in records),
            direct_original=sum(get(n, 0, 0) == 0 for n in names),
            wording=analyze([[get(n, i, j) for i in range(4)] for n in names for j in range(4)]),
            order=analyze([[get(n, i, j) for j in range(4)] for n in names for i in range(4)]),
            diagonal=analyze([[get(n, i, i) for i in range(4)] for n in names]),
            roles=[sum(get(n, i, j) == 0 for n in names for j in range(4)) for i in range(4)],
            ordered_choices=[sum(r[kind] is not None and (r[kind]-r["offset"]) % 4 == j
                                 for r in records) for j in range(4)])
    return report


def run(binary, source, cache, out):
    from tokenizers import Tokenizer
    encoder = Tokenizer.from_file(str(source / "tokenizer.json"))
    if (binary.name != "test-pups" or
            [encoder.encode(x, add_special_tokens=False).ids for x in "ABCD"] != [[32],[33],[34],[35]]):
        raise ValueError("invalid binary name or token mapping")
    env = {k: v for k, v in os.environ.items() if not k.startswith("PUPS_")}
    env.update(PUPS_LETTERS="1", PUPS_SLOTS="2701")
    rows = []
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "ids.u32"
        for i, (name, _, _) in enumerate(CASES):
            for lane in range(len(ROLES)):
                for j in range(4):
                    rotation = (j+lane+i) % 4
                    text, offset = task(i, lane, rotation)
                    ids = encoder.encode(text, add_special_tokens=False).ids
                    path.write_bytes(struct.pack(f"<{len(ids)}I", *ids))
                    result = subprocess.check_output(
                        [binary.resolve(), source, cache, "mock", path, "1"],
                        env=env, text=True)
                    meta, letters, step = map(json.loads, result.splitlines())
                    if (meta["scope"] != "Strix lab, synthetic telemetry" or meta["slots"] != 2701
                            or step["positions"] != len(ids) or step["console_qualified"]):
                        raise ValueError("unexpected lab scope")
                    scores = letters["letter_logits"]
                    if len(scores) != 4 or not all(map(math.isfinite, scores)):
                        raise ValueError("invalid scores")
                    winner = max(range(4), key=scores.__getitem__)
                    top = step["top5"][0]
                    if 32 <= top <= 35 and winner != top-32:
                        raise ValueError("letter ordering mismatch")
                    row = dict(task=name, lane=lane, rotation=rotation, offset=offset,
                               letter_logits=scores, top=top, forced=(winner+offset) % 4,
                               greedy=(top-32+offset) % 4 if 32 <= top <= 35 else None,
                               positions=len(ids), expert_bytes=step["expert_bytes_total"],
                               prompt_ms=step["step_ms"], load_ms=meta["load_ms"])
                    rows.append(row)
                    print(json.dumps(row), file=out, flush=True)
            print(name, len(rows), flush=True)
    return dict(scope="Strix lab v2. 12 development cases, 4 role suffixes and all four cyclic "
                      "rotations per case. Conditional decisions use raw A-D logits only. "
                      "No parallel machines, no training or held-out accuracy estimate.",
                console_qualified=False, binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),
                positions=sum(r["positions"] for r in rows),
                logical_expert_bytes=sum(r["expert_bytes"] for r in rows),
                report=evaluate(rows))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("binary", "source", "cache", "out"):
        p.add_argument(key, type=Path)
    args = p.parse_args()
    with args.out.with_suffix(".jsonl").open("x") as f:
        summary = run(args.binary, args.source, args.cache, f)
    with args.out.with_suffix(".json").open("x") as f:
        json.dump(summary, f, indent=2)
        f.write("\n")
