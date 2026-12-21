"""Exercise file-backed exact prefix reuse across cold lab processes.

Run from a private Strix build folder directly under the prepared cache.
Use fresh temporary storage. The files contain sensitive model state.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile

ROLES = ("implement", "review", "test", "design")


def trial(ids, k, steps, save=None, restore=None, digest=None, fail=None, **extra):
    env = {k: v for k, v in os.environ.items() if not k.startswith("PUPS_")}
    env.update(PUPS_PREFIX=str(k), PUPS_SCORES="1", PUPS_RANKS="1", PUPS_SLOTS="2701")
    if save:
        env.update(PUPS_SAVE=str(save))
    if restore:
        env.update(PUPS_RESTORE=str(restore), PUPS_TRUSTED_DIGEST=digest)
    env.update(extra)
    result = subprocess.run(["./test-pups", "../source", "..", "mock", ids, str(steps)],
                            env=env, capture_output=True)
    rows = [json.loads(line) for line in result.stdout.splitlines()]
    if fail:
        if result.returncode != 3 or fail.encode() not in result.stderr or len(rows) != 1:
            raise RuntimeError(("expected rejection", result.returncode, result.stderr[-100:]))
        return result.stderr.decode().strip()
    if result.returncode or rows[0]["scope"] != "Strix lab, synthetic telemetry":
        raise RuntimeError((result.returncode, result.stderr[-120:]))
    checkpoint = rows[1] if save or restore else None
    if checkpoint and checkpoint["snapshot"] != ("save" if save else "restore"):
        raise ValueError("snapshot operation")
    scores = [r["scores_sha256"] for r in rows if "scores_sha256" in r]
    points = [r for r in rows if "top5" in r]
    n = Path(ids).stat().st_size // 4
    ranks = result.stderr if restore else result.stderr[k*40*256:]
    if (len(points) != steps or len(scores) != steps or len(ranks) != (n-k+steps-1)*40*256
            or points[-1]["positions"] != n+steps-1):
        raise ValueError("incomplete trial")
    return dict(top_ids=[p["top5"][0] for p in points], load_ms=rows[0]["load_ms"], prompt_ms=points[0]["step_ms"],
                feedback_ms=round(sum(p["step_ms"] for p in points[1:]), 3),
                prompt_expert_bytes=points[0]["expert_bytes_total"],
                feedback_expert_bytes=points[-1]["expert_bytes_total"]-points[0]["expert_bytes_total"],
                engram_bytes=points[-1]["engram_bytes_total"], peak_kib=points[-1]["peak_kib"],
                continuation_ranks_sha256=hashlib.sha256(ranks).hexdigest(),
                all_logits_sha256=hashlib.sha256("".join(scores).encode()).hexdigest(),
                snapshot=checkpoint)


def run(folder, steps):
    files = [Path(f"role-{r}.u32") for r in ROLES]
    k = 126
    if len({p.read_bytes()[:k*4] for p in files}) != 1:
        raise ValueError("prefix mismatch")
    state = folder / "prefix.bin"
    roles = {}
    for i, ids in enumerate(files):
        base = trial(ids, k, steps, save=state if i == 0 else None)
        if i == 0:
            digest = base["snapshot"]["sha256"]
            with state.open("rb") as f:
                if hashlib.file_digest(f, "sha256").hexdigest() != digest:
                    raise ValueError("external checksum")
        restored = trial(ids, k, steps, restore=state, digest=digest)
        for key in ("continuation_ranks_sha256", "all_logits_sha256"):
            if base[key] != restored[key]:
                raise ValueError(f"{ids} {key} mismatch")
        roles[ROLES[i]] = dict(fresh=base, resumed=restored)
        print(ROLES[i], base["prompt_ms"], restored["prompt_ms"], flush=True)
    errors = {}

    def reject(key, why, ids=files[0], sha=digest, **kwargs):
        errors[key] = trial(ids, k, 1, restore=state, digest=sha, fail=why, **kwargs)

    changed = folder / "different.u32"
    changed.write_bytes(struct.pack("<I", 3)+files[0].read_bytes()[4:])
    reject("wrong_tokens", "identity", ids=changed)
    reject("wrong_chunk", "identity", PUPS_CHUNK="32")
    reject("wrong_receipt", "digest", sha="0"*64)
    with state.open("r+b") as f:
        f.seek(-1, 2)
        b = f.read(1)
        f.seek(-1, 2)
        f.write(bytes([b[0] ^ 1]))
    reject("corrupt", "digest")
    with state.open("ab") as f:
        f.write(b"x")
    reject("oversized", "length")
    with state.open("r+b") as f:
        f.truncate(1024)
    reject("truncated", "short transfer")
    return dict(scope="Strix lab v2. Each process cold at application level. System cache uncontrolled. "
                      "Split at 126 on both arms. First fresh pass includes durable creation. "
                      "All prompt times include snapshot I/O but exclude model startup.",
                executable_sha256=hashlib.sha256(Path("./test-pups").read_bytes()).hexdigest(),
                prefix_tokens=k, steps=steps, slots=2701, console_qualified=False,
                roles=roles, rejections=errors)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    p.add_argument("--steps", type=int, default=49)
    args = p.parse_args()
    with tempfile.TemporaryDirectory(dir=".") as scratch:
        data = run(Path(scratch), args.steps)
    with args.out.open("x") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
