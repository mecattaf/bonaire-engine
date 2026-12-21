"""Twelve fixed first-token probes for two pinned dense GGUFs, on Strix only."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import tempfile

from references.loyal_choices import CASES, task

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LETTERS = "ABCD"
MODELS = {
    "original": "fd6c4ab8bad7bd626b70c14fe139818b2501c54ced96130672afc01aed8ec079",
    "chips": "29d7703ed9cdf4e2a8bafc42e838972a6fe6179dbdcacd0dfdad39c1af8092cf",
}


def fixture(i):
    # Reuse the exact user turn and option order. Replace only the chat wrapper
    # with the dense checkpoints' one-user, no-tools, enable_thinking=false case.
    text, offset = task(i, 0, rotation=0)
    head = "<|im_start|>system\nReasoning effort is set to off.<|im_end|>\n"
    tail = "<|im_start|>assistant\n<think></think>"
    if not text.startswith(head + "<|im_start|>user\n") or not text.endswith(tail):
        raise ValueError("unexpected source template")
    dense = text[len(head):-len(tail)] + "<|im_start|>assistant\n<think>\n\n</think>\n\n"
    return dense, LETTERS[-offset % 4]


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def build(work, cpp, lib):
    prompts = "".join(json.dumps(fixture(i)[0]) + ",\n" for i in range(len(CASES)))
    (work / "prompts.inc").write_text(prompts)
    flags = ["-march=btver2", "-mtune=btver2", "-mno-avx2", "-mno-fma", "-mno-bmi2",
             "-ffp-contract=off", "-Wall", "-Werror", "-I.", f"-I{cpp}/ggml/src",
             f"-I{cpp}/ggml/include", f"-I{cpp}/include"]
    dot = ROOT / "engines/loyal/jaguar/tq1.c"
    libs = [lib / "src/libllama.a", *sorted((lib / "ggml/src").glob("libggml*.a"))]
    subprocess.run([os.environ["CC"], *flags, "-std=gnu11", "-O3", "-c", dot, "-o", "tq1.o"],
                   cwd=work, check=True)
    subprocess.run([os.environ["CXX"], *flags, "-std=c++17", "-O2", "-static", "-s",
                    HERE / "first.cpp", "tq1.o", "-Wl,--wrap=ggml_vec_dot_tq1_0_q8_K",
                    "-Wl,--start-group", *libs, "-Wl,--end-group", "-pthread", "-lm",
                    "-o", "first"], cwd=work, check=True)
    subprocess.run(["python3", ROOT / "tools/check_jaguar.py", "first", "--objdump",
                    os.environ["OBJDUMP"], "--out", "isa.json"], cwd=work, check=True)
    return {p.name: sha(p) for p in (work / "first", work / "prompts.inc", dot, *libs)}


def run_model(work, model, expected, journal):
    with model.open("rb") as f:
        st = os.fstat(f.fileno())
        if st.st_size != 6163839520 or hashlib.file_digest(f, "sha256").hexdigest() != expected:
            raise ValueError("wrong checkpoint")
        rows = []
        for i, (name, _, _) in enumerate(CASES):
            prompt, correct = fixture(i)
            run = subprocess.run([work / "first", f"/proc/self/fd/{f.fileno()}", chr(97 + i)],
                                 pass_fds=(f.fileno(),), cwd=work, capture_output=True)
            if run.returncode:
                raise RuntimeError(f"{name} status {run.returncode}: {run.stderr[-2000:]!r}")
            row = json.loads(run.stdout)
            piece = bytes.fromhex(row.pop("piece_hex")).decode("utf-8", "backslashreplace")
            ids, logits = row["answer_ids"], row["answer_logits"]
            if len(set(ids)) != 4 or len(logits) != 4 or max(logits) > row["logit"]:
                raise ValueError("invalid answer logits")
            ranking = sorted(range(4), key=lambda j: (-logits[j], ids[j]))
            order = "".join(LETTERS[j] for j in ranking)
            greedy = piece if piece in list(LETTERS) else None
            if greedy and (row["token"] != ids[LETTERS.index(greedy)] or order[0] != greedy):
                raise ValueError("inconsistent greedy token")
            rows.append(dict(task=name, correct=correct, piece=piece, greedy=greedy, ranking=order,
                             prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(), **row))
            print(json.dumps(dict(model_sha256=expected, **rows[-1])), file=journal, flush=True)
            print(name, repr(piece), order, flush=True)
        end = os.fstat(f.fileno())
        if (st.st_size, st.st_mtime_ns, st.st_ctime_ns) != (end.st_size, end.st_mtime_ns, end.st_ctime_ns):
            raise ValueError("model changed during run")
    return dict(model_sha256=expected, results=rows,
                greedy_valid=sum(r["greedy"] is not None for r in rows),
                greedy_correct=sum(r["greedy"] == r["correct"] for r in rows),
                constrained_correct=sum(r["ranking"][0] == r["correct"] for r in rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("cpp", "lib", "original", "chips", "output"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    if platform.node() != "strix-coordinator" or len(CASES) != 12:
        raise SystemExit("requires Strix and the fixed twelve-case fixture")
    args.output.mkdir()
    with tempfile.TemporaryDirectory(dir=args.output.resolve()) as temp:
        work = Path(temp)
        hashes = build(work, args.cpp.resolve(), args.lib.resolve())
        progress = args.output / "partial.jsonl"
        with progress.open("x") as journal:
            models = {k: run_model(work, getattr(args, k), digest, journal)
                      for k, digest in MODELS.items()}
        for a, b in zip(*(m["results"] for m in models.values()), strict=True):
            for key in ("task", "correct", "prompt_sha256", "prompt_ids", "answer_ids"):
                if a[key] != b[key]:
                    raise ValueError("paired inputs differ")
        receipt = dict(scope="Strix CPU, static Jaguar SSSE3, one greedy prediction per fresh process",
                       console_qualified=False, lane=0, rotation=0, thinking=False,
                       context=16384, batch=64, threads=6, answer_order=LETTERS,
                       sha256=hashes, isa=json.loads((work / "isa.json").read_text()), models=models)
        with (args.output / "paired.json").open("x") as f:
            json.dump(receipt, f, indent=2)
            f.write("\n")
        progress.unlink()


if __name__ == "__main__":
    main()
