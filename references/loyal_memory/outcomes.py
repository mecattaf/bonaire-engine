"""Audit paired answer receipts without requiring the model or embedding service."""
from hashlib import sha256
import json
import math
from pathlib import Path
import statistics

from references.loyal_memory.catalog import CASES, DOCS, REV

ARMS=("absent","foil","cue","irrelevant","lexical","4096","hybrid")


def read_answers(path,ranks,*,archived=False):
    if (ranks["revision"]!=REV or [x["target"] for x in ranks["results"]]!=[q[0] for q in CASES]):
        raise ValueError("wrong rank study")
    head,*records=map(json.loads,path.read_text().splitlines())
    if archived and (head["plan"]!="9c768f79bc60937a33705008fe89c6fba8fa2b93ce2f4c7baa105e8d7b04e2c4"
                     or head["binary"]!="95cb0faa68bde7f7fa69838b88e3c3e467d76502ea7977d329421b4ec5b0b596"):
        raise ValueError("unexpected archived plan")
    if (head["console_qualified"] or head["revision"]!=REV or head["unique"]!=len(records) or
        head["plan"]!=sha256(json.dumps([r["input"] for r in records],sort_keys=True).encode()).hexdigest()):
        raise ValueError("unverified incomplete study")
    names=[d[0] for d in DOCS]
    out={m:{} for m in ARMS}
    for r in records:
        p=r["input"]
        s=r["scores"]
        key=(p["task"],p["repeat"])
        pos=next(i for i,c in enumerate(CASES) if c[0]==key[0])
        if (len(s)!=4 or not all(map(math.isfinite,s)) or p["offset"]!=(pos+2*key[1])%4 or
                p["positions"]>160 or not 0<=p["extra"]<=48 or r["expert"]<=0):
            raise ValueError("unexpected study record")
        label=(-p["offset"])%4
        winner=max(range(4),key=s.__getitem__)
        valid=32<=r["top"]<=35
        if valid and winner!=r["top"]-32:
            raise ValueError("top and constrained disagree")
        for arm,doc in p["arms"].items():
            if arm not in out or key in out[arm] or (arm=="absent")!=(doc is None):
                raise ValueError("mislabelled or duplicate arm")
            if doc is not None and doc not in names:
                raise ValueError("unknown card")
            if arm in ("lexical","4096","hybrid","cue"):
                ranker="4096" if arm=="cue" else arm
                if ranks["results"][pos]["ranks"][ranker][0]!=doc:
                    raise ValueError("wrong retrieval")
            if arm in ("foil","irrelevant") and doc==key[0]:
                raise ValueError("control selected intended passage")
            out[arm][key]=dict(greedy=int(r["top"]==32+label),forced=int(winner==label),
                               valid=int(valid),extra=p["extra"],positions=p["positions"],
                               margin=s[label]-max(v for i,v in enumerate(s) if i!=label),
                               expert=r["expert"],ms=r["ms"],load=r["load"])
    keys={(c[0],j) for c in CASES for j in (0,1)}
    if any(v.keys()!=keys for v in out.values()):
        raise ValueError("missing trial")
    for d in out.values():
        for k,r in d.items():
            if r["positions"]-r["extra"]!=out["absent"][k]["positions"]:
                raise ValueError("budget mismatch")
    return out


def describe(rows):
    results={}
    for arm,experiments in rows.items():
        counts={k:sum(r[k] for r in experiments.values()) for k in ("greedy","valid","forced","expert","extra")}
        counts["both"]=[name for name,_,_ in CASES if all(experiments[name,j]["greedy"] for j in (0,1))]
        counts["range"]=[f(r["extra"] for r in experiments.values()) for f in (min,max)]
        changes={}
        for base in ("absent","foil" if arm=="cue" else "irrelevant"):
            pairs=[(rows[base][key],r) for key,r in experiments.items()]
            deltas=[b["margin"]-a["margin"] for a,b in pairs]
            changes[base]=dict(gained=sum(a["greedy"]<b["greedy"] for a,b in pairs),
                               lost=sum(a["greedy"]>b["greedy"] for a,b in pairs),
                               closer=sum(v>0 for v in deltas),
                               median_margin_delta=round(statistics.median(deltas),4),
                               max_length_delta=max(abs(a["extra"]-b["extra"]) for a,b in pairs))
        results[arm]=dict(**counts,paired=changes)
    return results


def bank_hits(report):
    result={}
    for key,rows in (("code",report["results"][:12]),("guides",report["results"][12:])):
        result[key]={m:[sum(0<r["methods"][m]["rank"]<=k for r in rows) for k in (1,3,5,20)]
                     for m in rows[0]["methods"]}
    return result


if __name__=="__main__":
    import sys
    d=Path(sys.argv[1])
    rows=read_answers(d/"answers.jsonl",json.loads((d/"ranks.json").read_text()))
    print(json.dumps(dict(answers=describe(rows),bank=bank_hits(json.loads((d/"full.json").read_text()))),
                     indent=2))
