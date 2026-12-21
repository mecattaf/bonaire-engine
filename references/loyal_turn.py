"""Replay a real calculator call and compare a new prompt with a restored turn."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile

from references.loyal_calculator import evaluate, run_model, STOP


def check_prefix(first_ids, first, second_ids):
    expected = first_ids + first["ids"][:-1]
    n = first["snapshot"]["tokens"]
    if (first["ids"][-1] not in STOP or n != len(expected) or n >= len(second_ids)
            or expected != second_ids[:n] or second_ids[n] != first["ids"][-1]):
        raise ValueError("tool template or tokenization drift")


def campaign(args):
    with tempfile.TemporaryDirectory(dir=".") as scratch:
        path = Path(scratch)/"turn.bin"
        active = None
        index = 0

        def run(opt, ids, seed):
            nonlocal active, index
            if active is None:
                saved = run_model(opt, ids, seed, save=path, hashes=True)
                active = (ids, saved)
                return saved
            previous, first = active
            check_prefix(previous, first, ids)
            def fresh():
                return run_model(opt, ids, seed, hashes=True)
            def resume():
                return run_model(opt, ids, seed, restore=(path, first["snapshot"]), hashes=True)
            if (index//2 + index%2) % 2:
                restored, base = resume(), fresh()
                order = "restore-first"
            else:
                base, restored = fresh(), resume()
                order = "fresh-first"
            restored["control"] = base
            restored["order"] = order
            for key in ("scores_sha256","ids","prompt_sha256"):
                restored["same_"+key] = base[key] == restored[key]
            active = None
            path.unlink()
            index += 1
            return restored

        for item in evaluate(args, run, (("calculator",None), ("calculator",37))):
            if active is not None or not item.get("arguments_correct"):
                raise ValueError("expected bounded tool turn")
            yield item


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("binary","source","cache","out"):
        p.add_argument(key, type=Path)
    opt = p.parse_args()
    with opt.out.open("x") as f:
        print(json.dumps(dict(scope="Strix lab, text, synthetic arithmetic. New processes. "
                                   "First turn saves after final prediction and before stop feedback. "
                                   "Second prompt fresh vs resumed. Prompt timing includes restore. "
                                   "Save I/O is reported separately. System caches uncontrolled.",
                              binary=hashlib.sha256(opt.binary.read_bytes()).hexdigest(),
                              console_qualified=False)), file=f)
        for item in campaign(opt):
            print(json.dumps(item), file=f, flush=True)
            print(item["inputs"],item["seed"],item["passed"],item["second"]["same_scores_sha256"],flush=True)
