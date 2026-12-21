"""Offline cost replay. Separate a syntax check, conservation and exact task verification."""
from collections import Counter
import json
from pathlib import Path
from references.loyal_memory import procedure as p


def check(c,r,level):
    if level not in ("syntax","arguments","exact"):
        raise ValueError(level)
    text=r["text"]
    if not r["run"]["completed"] or not text.isascii() or len(text)>320:
        return False
    m=p.CALL.fullmatch(text.strip(" \t\r\n"))
    if not m or m[1]!=c.name:
        return False
    if level=="syntax":
        return True
    args=[v.strip() for v in m[2].split(",")]
    if sorted(args)!=sorted(c.args.split()):
        return False
    if level=="arguments":
        return True
    # Uses input metadata, never the answer key. In this restricted grammar
    # this tool could return the correct result directly.
    return c.name+"("+", ".join(args)+")"==p.deterministic(c)


def load(d):
    rows=list(map(json.loads,(d/"calls.jsonl").read_text().splitlines()))
    p.summary(rows)
    for a in ("bare","compact"):
        h,*batch=map(json.loads,(d/(a+".jsonl")).read_text().splitlines())
        if h["binary"]!=p.BINARY or h["console_qualified"] or any(r["arm"]!=a for r in batch):
            raise ValueError("unrecognized receipts")
        rows+=batch
    data={(r["name"],r["arm"]):r for r in rows}
    keys={(c.name,a) for c in p.CASES for a in ("bare","compact",*p.ARMS)}
    if set(data)!=keys or len(data)!=len(keys):
        raise ValueError("invalid design")
    for c in p.CASES:
        for a in ("bare","compact",*p.ARMS):
            r=data[c.name,a]
            if (r["grade"]!=p.grade(c,r["text"],r["run"]["completed"])
                    or check(c,r,"exact")!=(r["grade"]=="pass")):
                raise ValueError("independent grading mismatch")
    return data


def replay(data,arms,level="exact",cap=16384):
    spent=Counter(dict(calls=0,prompt=0,generated=0,expert_bytes=0,accepted=0,correct=0,wrong=0))
    ledger=[]
    for c in p.CASES:
        attempted=[]
        accepted=False
        selected=arms(c) if callable(arms) else arms
        for arm in selected:
            r=data[c.name,arm]
            run=r["run"]
            # Reserve the maximum possible continuation before launching.
            if run["prompt"]+63>cap:
                continue
            spent.update(calls=1,prompt=run["prompt"],generated=len(run["ids"]),
                         expert_bytes=run["expert_bytes"])
            attempted.append(arm)
            if check(c,r,level):
                accepted=True
                spent["accepted"]+=1
                spent["correct" if r["grade"]=="pass" else "wrong"]+=1
                break
        ledger.append(dict(name=c.name,attempted=attempted,accepted=accepted))
    return dict(**spent,unresolved=len(p.CASES)-spent["accepted"],ledger=ledger)


def study(d):
    data=load(d)
    single={}
    for arm in ("bare","compact",*p.ARMS):
        items=[data[c.name,arm] for c in p.CASES]
        single[arm]=dict(grades=dict(Counter(r["grade"] for r in items)),
                         max_prompt=max(r["run"]["prompt"] for r in items),
                         **replay(data,[arm]))
    routes={f"{a}_{gate}":replay(data,[a,"procedure"],gate)
            for a in ("bare","compact","brief") for gate in ("syntax","arguments","exact")}
    # Exploratory, chosen after seeing the fixed examples. No gold-key
    # access in the selector. A fresh task family must validate the cutoff.
    for n in (3,4):
        routes[f"arity_{n}"]=replay(data,lambda c: ["procedure" if len(c.args.split())>=n else "brief"])
    return dict(scope="Post-hoc routing simulation from four separate cold runs per case. "
                      "No timing, warm state, actual PS4 or general code verification.",
                single=single,routes=routes)


if __name__=="__main__":
    import sys
    print(json.dumps(study(Path(sys.argv[1])),indent=2))
