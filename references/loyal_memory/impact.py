"""Strix only. One prepared context and eight separate line-number predictions."""
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
from references.loyal_facts import render
from references.loyal_memory.prepare import prompt, plans, MODES


def run_group(group,mode,plan,encode,tok,continuous=False):
    tasks=plan["tasks"]
    prompts=[encode(prompt(t,mode)) for t in tasks]
    full=len(os.path.commonprefix(prompts))
    # Count complete 64-token chunks of the stable map. All other arms share
    # only the fixed instructions, with an identical boundary across tasks.
    cut=full//64*64 if mode=="map" else 56
    if not 0<cut<=full or cut>=min(map(len,prompts)):
        raise ValueError("unusable shared prefix")
    env={k:v for k,v in os.environ.items() if not k.startswith("PUPS_")}
    if continuous:
        env["PUPS_BRANCH_SCORE"]="1"
    with tempfile.TemporaryDirectory(dir=".") as scratch:
        files=[]
        for i,ids in enumerate(prompts):
            path=Path(scratch)/str(i)
            path.write_bytes(struct.pack(f"<{len(ids)}I",*ids))
            files.append(path)
        res=subprocess.run(["./test-branches","../source","..","mock",str(cut),"12",*files],
                           env=env,capture_output=True,text=True)
    if res.returncode:
        raise RuntimeError(res.returncode,res.stderr[-160:])
    h,*lines=map(json.loads,res.stdout.splitlines())
    if h["console_qualified"] or len(lines)%2:
        raise ValueError("unexpected lab scope")
    index=0
    prev=h["prefix_expert_bytes"]
    runs=[]
    for i,(t,ids) in enumerate(zip(tasks,prompts,strict=True)):
        chosen=[]
        ms=0
        scores=[]
        while index<len(lines) and lines[index]["branch"]==i:
            meta,p=lines[index:index+2]
            index+=2
            if (meta["step"]!=len(chosen) or p["console_qualified"]
                    or p["positions"]!=len(ids)+len(chosen)):
                raise ValueError("step order")
            ms+=p["step_ms"]
            chosen.append(p["top5"][0])
            scores.append(meta["scores_sha256"])
        if not 1<=len(chosen)<=12:
            raise ValueError("output count")
        stop=chosen[-1] in (248044,248046)
        text=tok.decode(chosen[:-1] if stop else chosen,skip_special_tokens=False).strip()
        runs.append(dict(family=t["family"],positions=len(ids),prompt_sha256=sha256(
                         struct.pack(f"<{len(ids)}I",*ids)).hexdigest(),output=text,stopped=stop,
                         ids=chosen,scores_sha256=sha256("".join(scores).encode()).hexdigest(),
                         correct=stop and text==t["expected"],valid=stop and text in t["options"],
                         ms=round(ms,3),expert_bytes=p["expert_bytes_total"]-prev))
        prev=p["expert_bytes_total"]
    if index!=len(lines):
        raise ValueError("extra output")
    return dict(group=group,mode=mode,split=cut,common=full,header=h,runs=runs,
                expert_bytes=prev,seconds=round((h["load_ms"]+h["prefix_ms"]+sum(r["ms"] for r in runs))/1000,4))


def run(folder,out):
    encode,tok=render(Path("../source"))
    continuous=os.environ.get("PUPS_BRANCH_SCORE")=="1"
    header=dict(continuous=continuous,plans={g:plans(folder,g) for g in ("kythe","clang")},
                binary=sha256(Path("test-branches").read_bytes()).hexdigest(),
                scope="Strix lab. One fresh batch per group and mode. No PS4.",console_qualified=False)
    if out.exists():
        first,*done=map(json.loads,out.read_text().splitlines())
        if first!=header:
            raise ValueError("changed plan")
    else:
        done=[]
        with out.open("x") as f:
            print(json.dumps(header),file=f)
    order=[(g,m) for i in range(len(MODES)) for g,m in
           (("kythe",MODES[i]),("clang",MODES[-1-i]))]
    if [(r["group"],r["mode"]) for r in done]!=order[:len(done)]:
        raise ValueError("incomplete design")
    with out.open("a") as f:
        for g,m in order[len(done):]:
            r=run_group(g,m,header["plans"][g],encode,tok,continuous)
            print(json.dumps(r),file=f,flush=True)
            print(g,m,sum(q["correct"] for q in r["runs"]),r["expert_bytes"],flush=True)


if __name__=="__main__":
    import sys
    run(*map(Path,sys.argv[1:]))
