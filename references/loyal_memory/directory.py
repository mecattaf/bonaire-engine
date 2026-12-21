"""One immutable directory, twelve independent questions and a selective correction."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile

from references.loyal_calculator import run_model
from references.loyal_facts import cases, render, note
from engines.loyal.pups.snapshot_lab import trial
import struct


def baseline():
    return sorted((c for c in cases() if c["mode"]=="all_current"),key=lambda c:c["i"])


def shared_boundary(inputs):
    if not inputs or min(map(len,inputs))<2:
        raise ValueError("empty prompt")
    shared = len(os.path.commonprefix(inputs))
    k = (shared//64)*64
    if not 0 < k < min(map(len,inputs)):
        raise ValueError("requires at least one aligned common prompt chunk and a suffix")
    return shared,k


def evaluate(opt):
    encode,tok = render(opt.source)
    items = baseline()
    inputs = [encode(c["content"]) for c in items]
    shared,k = shared_boundary(inputs)
    if opt.binary.resolve() != (Path.cwd()/"test-pups").resolve():
        raise ValueError("requires private native build folder")
    with tempfile.TemporaryDirectory(dir=".") as scratch:
        path = Path(scratch)/"directory.bin"
        results = []
        for i,(query,ids) in enumerate(zip(items,inputs,strict=True)):
            if i==0:
                output = run_model(opt,ids,None,save=path,split=k,hashes=True)
                receipt = output["snapshot"]
            else:
                output = run_model(opt,ids,None,restore=(path,receipt),hashes=True)
            answer = tok.decode(output["ids"][:-1] if output["completed"] else output["ids"],
                                skip_special_tokens=False).strip()
            results.append(dict(i=i,answer=answer,passed=output["completed"] and answer==query["expected"],
                                run=output))
            print(i,results[-1]["passed"],flush=True)
        # One earlier record changed. The previous directory is stale even
        # on a question about a different subject. Reject before generation.
        edit = items[1]["content"].replace(note(0,2),note(0,1))
        ids = encode(edit)
        changed = len(os.path.commonprefix([inputs[1],ids]))
        if changed >= k:
            raise ValueError("fixture did not change prefix")
        prompt = Path(scratch)/"changed.u32"
        prompt.write_bytes(struct.pack(f"<{len(ids)}I",*ids))
        failure = trial(prompt,k,1,restore=path,digest=receipt["sha256"],fail="snapshot identity")
    return dict(binary=sha256(opt.binary.read_bytes()).hexdigest(),console_qualified=False,
                scope="Strix lab. Twelve unrelated requests to the same fixed directory. "
                      "Greedy. Creator includes save time. Cold processes. No shared writable state.",
                shared=shared,split=k,first_changed_position=changed,rejection=failure,results=results)


def compare(directory, controls):
    if len(controls)!=13 or controls[0]["binary"]!=directory["binary"]:
        raise ValueError("incomplete or different binary")
    ordered = sorted(controls[1:],key=lambda c:c["case"]["i"])
    for q,r,control in zip(baseline(),directory["results"],ordered,strict=True):
        if q!=control["case"] or q["i"]!=r["i"]:
            raise ValueError("question mismatch")
        if any(control["run"][k]!=r["run"][k] for k in ("scores_sha256","prompt_sha256","ids")):
            raise ValueError("output difference")
        if r["answer"]!=control["answer"] or r["passed"]!=control["passed"]:
            raise ValueError("scoring difference")
    return sum(len(x["run"]["ids"]) for x in ordered)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("binary","source","cache","out"):
        p.add_argument(key,type=Path)
    opt = p.parse_args()
    with opt.out.open("x") as f:
        json.dump(evaluate(opt),f,indent=2)
        f.write("\n")
