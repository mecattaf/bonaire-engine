"""Fixed, verifiable engineering microtasks for the Jaguar Strix lab only.

First option in source is correct. The model receives only a rotated list.
A single greedy letter is scored. No tool execution, retries or tuning.
"""
import argparse
import collections
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile

CASES = (
    ("bank", "How many bytes for exactly 10240 records of 850688 bytes?",
     ("8711045120", "8711147520", "871104512", "8711249920")),
    ("kv", "10 layers each keep a 512-element key and a 512-element value per token in FP16. MiB for 16384 tokens?",
     ("320", "160", "640", "335.54432")),
    ("wire", "Ideal minimum whole milliseconds, rounded UP, for 41,120,000 bytes over 1 Gbit/s (decimal)?",
     ("329", "328", "42", "330")),
    ("pages", "How many distinct 4096-byte pages intersect [850688,1701376) in a page-aligned file?",
     ("209", "208", "207", "210")),
    ("tail", "Python 3: what is list(range(10))[8:1:-3]?",
     ("[8,5,2]", "[8,5]", "[]", "[8,5,2,1]")),
    ("alias", "Python 3: a=[[1]]*2; a[0]+=[2]. What is a[1]?",
     ("[1,2]", "[1]", "[2]", "error")),
    ("width", "C with 32-bit unsigned int and uint64_t y. For unsigned int i=10239 which computes y=i*850688 exactly before assignment?",
     ("y=(uint64_t)i*850688;", "y=(uint64_t)(i*850688);", "y=i*850688u;", "all three")),
    ("bounds", "For uint64_t a,n,L, which accepts exactly the slices starting at a of length n that fit a buffer of L bytes, allowing an empty slice at L?",
     ("a<=L && n<=L-a", "a+n<=L", "n<=L-a", "a<L && n<=L-a")),
    ("retry", "An API permits retries ONLY for idempotent reads after timeout. A write timed out. Choose the permissible next action.",
     ("report unknown outcome", "retry once", "assume success", "assume failure")),
    ("deadline", "Rule: a lease is valid iff boot matches and 0<=now-issued<=5. Now=91, issued=86, boot matches. Action?",
     ("accept", "reject stale", "reject future", "reject wrong boot")),
    ("dependency", "A takes 4 s. B and C both need A and take 5 and 3 s. D needs both, takes 2 s. Two workers, no overhead. Earliest finish?",
     ("11 s", "14 s", "9 s", "10 s")),
    ("cache", "LRU cache capacity 3, initially empty. Access A B C A D B A. Total misses?",
     ("5", "4", "6", "3")),
)
ROLES = ("Answer directly.", "Check boundary cases.", "Trace the operations.", "Eliminate distractors.")


def task(i, lane, rotation=None):
    name, question, options = CASES[i]
    offset = (3*i+(lane if rotation is None else rotation)+1) % 4
    choices = "\n".join(f"{letter}. {options[(j+offset)%4]}" for j, letter in enumerate("ABCD"))
    return (f"<|im_start|>system\nReasoning effort is set to off.<|im_end|>\n"
            f"<|im_start|>user\n{question}\n{choices}\n{ROLES[lane]} "
            "Reply with only the letter A, B, C or D.<|im_end|>\n"
            "<|im_start|>assistant\n<think></think>"), offset


def select(answers):
    counts = collections.Counter(v for v in answers if v is not None)
    if not counts:
        return None
    best, count = counts.most_common(1)[0]
    return best if count >= 3 else None


def run(binary, source, cache):
    from tokenizers import Tokenizer
    if binary.name != "test-pups":
        raise ValueError("use only isolated Strix lab")
    t = Tokenizer.from_file(str(source / "tokenizer.json"))
    env = {k: v for k, v in os.environ.items() if not k.startswith("PUPS_")}
    env["PUPS_SLOTS"] = "2701"
    result = []
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "task.u32"
        for i, (name, _, _) in enumerate(CASES):
            runs = []
            for lane in range(4):
                text, offset = task(i, lane)
                ids = t.encode(text, add_special_tokens=False).ids
                path.write_bytes(struct.pack(f"<{len(ids)}I", *ids))
                raw = subprocess.check_output([binary.resolve(), source, cache, "mock", path, "1"],
                                              text=True, env=env)
                meta, output = map(json.loads, raw.splitlines())
                if (meta["scope"] != "Strix lab, synthetic telemetry" or meta["slots"] != 2701
                        or output["positions"] != len(ids) or output["console_qualified"]):
                    raise ValueError("unexpected lab scope")
                letter = t.decode([output["top5"][0]], skip_special_tokens=False)
                answer = ("ABCD".index(letter) + offset) % 4 if letter in list("ABCD") else None
                runs.append(dict(letter=letter, choice=answer, positions=len(ids),
                                 load_ms=meta["load_ms"], prompt_ms=output["step_ms"],
                                 expert_bytes=output["expert_bytes_total"]))
            answers = [r["choice"] for r in runs]
            result.append(dict(task=name, runs=runs, vote=select(answers), any_correct=0 in answers))
            print(name, answers, flush=True)
    return dict(scope="Strix lab, v2 greedy one-token microtasks, rotated choices, cold processes",
                console_qualified=False, binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),
                lane_correct=[sum(r["runs"][k]["choice"] == 0 for r in result) for k in range(4)],
                any_correct=sum(r["any_correct"] for r in result),
                accepted=sum(r["vote"] is not None for r in result),
                accepted_correct=sum(r["vote"] == 0 for r in result), results=result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("binary", "source", "cache", "output"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    with args.output.open("x") as f:
        json.dump(run(args.binary, args.source, args.cache), f, indent=2)
        f.write("\n")
