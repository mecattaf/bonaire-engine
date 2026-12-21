"""Strix integration failures. Run from a clean lab build directory under the prepared cache.
Use the same filesystem for temporary hard links. Source weights remain unmodified.
"""

import json
import os
import pathlib
import subprocess
import tempfile

p = pathlib.Path


def run(args, code, why, prod=False, **env):
    b = "./pups-trial" if prod else "./test-pups"
    r = subprocess.run([b, *args], capture_output=True, check=False, env={**os.environ, **env})
    assert r.returncode == code and why in r.stderr.decode() and b"top5" not in r.stdout, (
        r.returncode,
        r.stdout[-100:],
        r.stderr[-100:],
    )
    return {"exit": code, "message": r.stderr.decode().strip()}


args = ["../source", "..", "mock", "one.u32", "1"]
if not (p("../source").is_dir() and p("one.u32").is_file() and p("coding.u32").is_file()):
    raise SystemExit("Run below verified cache with source/ and both prompts prepared")
res = {}
res["no_lease"] = run(args, 40, "refused", True)
res["hot_initial"] = run(args, 40, "refused", TEST_HOT="1")
res["unknown_option"] = run(args + ["bad"], 3, "option")
res["too_many_steps"] = run(args[:-1] + ["65"], 3, "run limit")
res["midrun_hot"] = run(args[:3] + ["coding.u32", "1"], 40, "stopped", PUPS_LAB_TRIP="1")
with tempfile.TemporaryDirectory(dir=".") as d:
    f = p(d) / "ids"
    for name, data, reason in [
        ("short", b"abc", "length"),
        ("invalid", (248320).to_bytes(4, "little"), "token"),
        ("context", bytes(16385 * 4), "length"),
    ]:
        f.write_bytes(data)
        res[name] = run(args[:3] + [str(f), "1"], 3, reason)
    for n in ("bank", "pages"):
        (p(d) / n).mkdir()
        for entry in p("..", n).iterdir():
            if entry.is_file():
                os.link(entry, p(d) / n / entry.name)
    q = p(d) / "emb"
    q.mkdir()
    for f in ("inputs.sha256", "head.bin"):
        os.link(p("..", "emb", f), q / f)
    with (q / "inputs.bin").open("xb") as f:
        f.truncate(516505600)
    res["corrupt_input"] = run([args[0], d, *args[2:]], 3, "checksum")
print(res)
p("negative.json").write_text(json.dumps(res, indent=2) + "\n")
