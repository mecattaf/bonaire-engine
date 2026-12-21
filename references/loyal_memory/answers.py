"""Strix only. One independent, unmodified model process per distinct prompt."""
import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import struct
import subprocess
import tempfile

from references.loyal_facts import render
from references.loyal_memory.catalog import CASES, DOCS, REV


def question(q,choices,offset,passage):
    prompt=("Project reference\n"+passage+"\n" if passage else "")+q+"\n"
    return prompt+"".join(f"{letter}. {choices[(j+offset)%4]}\n"
                          for j,letter in enumerate("ABCD"))+"Reply with just one letter."


def design(ranks,encode):
    if ranks["revision"]!=REV:
        raise ValueError("revision")
    by_id={name:(cue,text) for name,_,cue,text in DOCS}
    for repeat in range(2):
        for i,((key,q,opts),entry) in enumerate(zip(CASES,ranks["results"],strict=True)):
            if entry["target"]!=key:
                raise ValueError("query order")
            offset=(i+repeat*2)%4
            links=entry["ranks"]
            selected={m:links[m][0] for m in ("lexical","4096","hybrid")}
            def ids(body):
                return encode(question(q,opts,offset,body))
            target=by_id[selected["4096"]]
            controls=[x for x in by_id if x!=key and x not in selected.values()]
            snippets=dict(absent="",
                          **{m:by_id[n][1] for m,n in selected.items()},
                          cue=target[0])
            for kind,j in (("irrelevant",1),("foil",0)):
                size=len(ids(target[j]))
                other=min(controls,key=lambda x:(abs(len(ids(by_id[x][j]))-size),x))
                snippets[kind]=by_id[other][j]
                selected[kind]=other
            selected["cue"]=selected["4096"]
            grouped={}
            base=len(ids(""))
            for mode,s in snippets.items():
                values=tuple(ids(s))
                if len(values)>base+48 or len(values)>160:
                    raise ValueError("token budget")
                grouped.setdefault(values,{})[mode]=selected.get(mode)
            order=list(grouped)
            j=(i+repeat)%len(order)
            for values in order[j:]+order[:j]:
                data=struct.pack(f"<{len(values)}I",*values)
                yield dict(task=key,repeat=repeat,offset=offset,arms=grouped[values],
                           positions=len(values),extra=len(values)-base,
                           sha256=sha256(data).hexdigest()),data


def run(args):
    encode,tok=render(args.source)
    if (args.binary.name!="test-pups" or
            [tok.encode(c,add_special_tokens=False).ids for c in "ABCD"]!=[[32],[33],[34],[35]]):
        raise ValueError("unexpected binary or vocabulary")
    plans=list(design(json.loads(args.ranks.read_text()),encode))
    head=dict(binary=sha256(args.binary.read_bytes()).hexdigest(),console_qualified=False,
              plan=sha256(json.dumps([p for p,d in plans],sort_keys=True).encode()).hexdigest(),
              unique=len(plans),revision=REV)
    env={k:v for k,v in os.environ.items() if not k.startswith("PUPS_")}
    env.update(PUPS_LETTERS="1",PUPS_SLOTS="2701")
    if args.resume:
        with args.out.open() as f:
            if json.loads(next(f))!=head:
                raise ValueError("stale plan")
            done=list(map(json.loads,f))
        if [r["input"] for r in done]!=[p for p,_ in plans[:len(done)]]:
            raise ValueError("partial mismatch")
    else:
        done=[]
        with args.out.open("x") as f:
            print(json.dumps(head),file=f)
    with args.out.open("a") as out,tempfile.TemporaryDirectory() as d:
        path=Path(d)/"input.u32"
        for i,(p,data) in enumerate(plans[len(done):],len(done)+1):
            path.write_bytes(data)
            raw=subprocess.check_output([args.binary.resolve(),args.source,args.cache,"mock",path,"1"],
                                        text=True,env=env)
            h,letters,step=map(json.loads,raw.splitlines())
            scores=letters["letter_logits"]
            if (h["scope"]!="Strix lab, synthetic telemetry" or h["slots"]!=2701 or
                    step["positions"]!=p["positions"] or step["console_qualified"] or
                    len(scores)!=4 or not all(map(math.isfinite,scores))):
                raise ValueError("unexpected output")
            print(json.dumps(dict(input=p,scores=scores,top=step["top5"][0],
                                  expert=step["expert_bytes_total"],ms=step["step_ms"],
                                  load=h["load_ms"])),file=out,flush=True)
            print(i,len(plans),p["task"],list(p["arms"]),flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("binary","source","cache","ranks","out"):
        parser.add_argument(key,type=Path)
    parser.add_argument("--resume",action="store_true")
    run(parser.parse_args())
