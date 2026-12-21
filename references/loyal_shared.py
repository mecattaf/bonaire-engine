"""Audit published quiz and benchmark outcomes using data only, no donor imports."""
from collections import defaultdict
import hashlib
import json
import lzma
from pathlib import Path
from statistics import mean
import sys

SITE = "7c8df4e183c700354147fd5f5e41081cd60fe160"
SITE2 = "f757a536f8ff2b8d195cecf1a570cf399a66fcaf"
# The upstream locks pin code and configurations. These local digest pins also
# bind the actual records, which were generated after the locks.
LOCK = {
    "run3": "844f3ba8f431df718802b58ba6822933bf3d09e1c77a3e627f66dac9fe198992",
    "confirm_para": "47ed354f0714e4a03685d5c5c6115137c2ec5e268435b8735fccca4d605833f6",
    "after_para": "551de61ed791e07c2c34ca2bfbd3b98f8949e735b92621b799dea9bdb9a5dcc8",
}
RECORDS = {
    "edit": "727a9755672df7bb523f9aefbe12c8d61eb0f2af6e43dd04547a36b8dc322d27",
    "bench": "f00413acaaddf76757cfba7aa484c797673c0cc5745e2c8bbeb882024e2cb4de",
    "scale": "a06511eb3ff914d399fc4e32aeacf082ac6f7018bd15179e7097b3d35c89dad6",
    "confirm_para": "d8f509f5c4ce2728ad29ba9babe857a778993bb64471ede41ae0bdb6e0c79d2c",
    "confirm_para_bench": "bcea44437033a40b3bfda66824eef00544517df1f1edf6ae89e5dd359579284f",
    "after_para": "683461a69614cb6041a4750f69e773f8a2af949cadbd96b53ad16c896161b132",
    "after_para_bench": "2bed7d80ef5c2dc874a71c55ae5e5e5408d411316186378818425d98358158a6",
    "one_word_keys": "9efca2321821fef34e18a7710f2c312cafcb4b95e7941ce9a592a3df587851e5",
    "original_keys": "c64a86ec64c72f8f600f40a85aeaddc89662c6892d432eb3337e303855de7b91",
}
MODELS = "ABC"
TASKS = {"mmlu": "acc", "winogrande": "acc", "piqa": "acc_norm",
         "arc_challenge": "acc_norm", "hellaswag": "acc_norm"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def checked(path, expected):
    data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == expected, f"digest mismatch: {path.name}")
    return data


def locks(root):
    verified = {}
    files = ["smem.py", "run.py", "analyze_edit.py", "analyze_scale.py", "analyze_bench.py"]
    for stage, digest in LOCK.items():
        folder = root / ("results_" + stage)
        hashes = json.loads(checked(folder / "LOCK.json", digest))["sha256"]
        if stage != "run3":
            files.append(stage + ".py")
        checked(folder / "locked_config.json", hashes["locked_config.json"])
        for name in files:
            checked(root / name, hashes[name])
        verified[stage] = sorted([*files, "locked_config.json"])
    return verified


def records(root, name):
    stage = name.removesuffix("_bench") if "para" in name else "run3"
    raw = checked(root / ("results_" + stage) / (name + ".jsonl.xz"), RECORDS[name])
    for line in lzma.decompress(raw).splitlines():
        yield json.loads(line)


def put(mapping, key, value):
    require(key not in mapping and value in (0, 1), "duplicate or invalid answer")
    mapping[key] = int(value)


def delta(before, after):
    require(before and before.keys() == after.keys(), "missing or unpaired answers")
    up = sum(after[k] > before[k] for k in before)
    down = sum(after[k] < before[k] for k in before)
    return dict(n=len(before), before=sum(before.values()), after=sum(after.values()),
                gained=up, lost=down, change_pp=round(100*(up-down)/len(before), 5))


def quizzes(root, stage):
    primary = stage == "edit"
    cells = defaultdict(dict)
    orders = {}
    for r in records(root, stage):
        unit = str(r["seed"]) if primary else r["unit"]
        if r["kind"] == "order":
            require(unit not in orders and sorted(r["order"]) == list(MODELS), "write order")
            orders[unit] = r["order"]
        if r["kind"] not in ("mc", "chat_free", "reverse"):
            continue
        if r["kind"] == "mc" and r["t"] not in (1, 2, 3):
            continue
        if primary:
            if r["state"] not in ("M0", "M1", "M2", "M3") or r["set"] == "D0":
                continue
            arm, writer, pos = r["arm"], r["set"].removeprefix("F_"), int(r["state"][1])
        else:
            arm, writer, pos = unit.split("|")[0], r["set"], r["pos"]
        if writer != r["reader"]:
            cell = cells[arm, unit, writer, pos, r["kind"]]
            put(cell, (r["reader"], r["e"], r["t"]), r["correct"])
    result = {}
    for arm in (("sentences", "paragraphs") if primary else ("plain", "stem", "double")):
        units = sorted(u for u in orders if primary or u.startswith(arm + "|"))
        require(len(units) == 6, "missing sequences")
        measures = {}
        for kind in (("mc", "chat_free") if primary else ("mc", "chat_free", "reverse")):
            before, after = {}, {}
            for u in units:
                for pos, writer in enumerate(orders[u], 1):
                    end = 3 if kind == "chat_free" else pos
                    left = cells[None if primary else arm, u, writer, 0, kind]
                    right = cells[arm, u, writer, end, kind]
                    require(len(left) == len(right) == 60, "incomplete writer cell")
                    before.update({(u, writer, k): v for k, v in left.items()})
                    after.update({(u, writer, k): v for k, v in right.items()})
            measures[kind] = delta(before, after)
        result[arm] = measures
    return result

def replay(root):
    # Compare both runs on every model, including each writer itself.
    rows = defaultdict(dict)
    for name in ("after_para", "confirm_para"):
        for r in records(root, name):
            if r["kind"] != "mc" or r["t"] not in (1, 2, 3):
                continue
            if name == "after_para":
                pos = {"setup": 0, "writes": 3}[r["state"]]
                unit = r["unit"].removeprefix("replay|")
            else:
                pos, unit = r["pos"], r["unit"]
            arm = unit.split("|")[0]
            if arm in ("plain", "stem") and pos in (0, 3):
                put(rows[arm, pos, name], (unit, r["reader"], r["set"], r["t"], r["e"]), r["correct"])
    result = {}
    for arm in ("plain", "stem"):
        for pos in (0, 3):
            tally = delta(rows[arm, pos, "confirm_para"], rows[arm, pos, "after_para"])
            require(tally["n"] == 1620, "incomplete replay")
            result[f"{arm}_{pos}"] = dict(questions=tally["n"], flips=tally["gained"]+tally["lost"])
    return result


def oldest(root):
    writers, before, after = {}, {}, {}
    for r in records(root, "scale"):
        if r["kind"] == "write":
            writers[r["k"]] = r["writer"]
        if r["kind"] == "mc" and r["j"] <= 20 and r["k"] in (0, 200):
            put(after if r["k"] else before, (r["j"], r["e"], r["reader"], r["t"]), r["correct"])
    require(set(writers) == set(range(1, 201)), "write count")
    keep = [{k: v for k, v in table.items() if k[2] != writers[k[0]]} for table in (before, after)]
    require(len(keep[0]) == 1200, "missing oldest facts")
    return delta(*keep)


def benchmarks(root, stage):
    # Equal weight per benchmark. Compare the same questions within each
    # seed. An additional contrast isolates the cost of replayed writes.
    seeds = [0] if stage == "bench" else [1, 2, 3]
    rows = defaultdict(dict)
    for r in records(root, stage):
        if r["kind"] != "q" or r.get("set", "main") != "main":
            continue
        model, state = r["reader"], r.get("state", r.get("arm"))
        task = "mmlu" if r["task"].startswith("mmlu") else r["task"]
        put(rows[model, state, task], (r.get("seed", 0), r["task"], r["doc"]), r[TASKS[task]])
    contrasts = {"bench": {"setup": (["M0"], "off"), "scaled": (["scaled"], "off")},
                 "confirm_para_bench": {a: ([a], "off") for a in ("plain", "stem", "double")},
                 "after_para_bench": {a + "-" + ref: ([f"writes:{a}:400", f"writes:{a}:401"],
                                                     "off" if ref == "off" else f"setup:{a}")
                                      for a in ("plain", "stem") for ref in ("off", "setup")}}
    output = {}
    for label, (states, ref) in contrasts[stage].items():
        output[label] = {}
        for m in MODELS:
            by_task = {}
            for task in TASKS:
                off = rows[m, ref, task]
                require({k[0] for k in off} == set(seeds), "missing seed")
                questions = {(t, i) for _, t, i in off}
                require(len(off) == len(seeds) * len(questions), "unbalanced seed coverage")
                vals = [delta(off, rows[m, s, task]) for s in states]
                by_task[task] = 100 * sum(v["gained"]-v["lost"] for v in vals) / (len(off)*len(vals))
            output[label][m] = dict(change_pp=round(mean(by_task.values()), 5),
                                    tasks_pp={k: round(v, 5) for k, v in by_task.items()})
    return output


def key_scheme(root, scheme):
    import math
    raw = json.loads(checked(root / "results" / scheme / "results.json", RECORDS[scheme]))
    readers = ("tinyllama", "qwen35")
    groups = defaultdict(dict)
    for test in raw["test"]:
        for r in readers:
            for arm, answers in test[r]["routed"].items():
                for answer in answers:
                    t = answer["t"]
                    put(groups[test["writer"] + "->" + r, arm, t != 0],
                        (test["set"], answer["i"], t), answer["correct"])
    require(len(groups) == 16, "routed cells")
    scores = {}
    for (pair, arm, held), row in sorted(groups.items()):
        require(len(row) == (180 if held else 60), "routed question count")
        scores.setdefault(pair, {})[arm + ("_held" if held else "_trained")] = round(100*mean(row.values()), 4)
    ppl = {r: {s: round(math.exp(raw["harm"][r][s]), 4)
               for s in ("off", "setup", "after_all_writes")} for r in readers}
    return dict(percent=scores, wikitext_perplexity=ppl)


def run(first, second):
    return dict(scope="Independent recount of saved binary outcomes, no donor execution or model inference",
                console_qualified=False, revision=SITE, followup_revision=SITE2,
                locked_inputs=locks(first), locked_manifest_sha256=LOCK, record_sha256=RECORDS,
                transfers_pp={k: quizzes(first, k) for k in ("edit", "confirm_para")},
                oldest=oldest(first), replay=replay(first),
                benchmarks={k: benchmarks(first, k) for k in ("bench", "confirm_para_bench", "after_para_bench")},
                word_keys={k: key_scheme(second, k) for k in ("original_keys", "one_word_keys")})


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1]), Path(sys.argv[2])), indent=2, allow_nan=False))
