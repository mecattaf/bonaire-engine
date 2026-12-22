"""One model, multiple independent queries. Compare every vocabulary digest to cold controls."""
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile

from engines.loyal.pups.snapshot_lab import ROLES
from references.loyal_memory.directory import baseline
from references.loyal_facts import render


def trial(files,n,cap,expected,score=False,profile=None,layer_width=None):
    env={k:v for k,v in os.environ.items() if not k.startswith("PUPS_")}
    env["PUPS_RANKS"]="1"
    if score:
        env["PUPS_BRANCH_SCORE"]="1"
    if layer_width is not None:
        if layer_width not in (1,6) or profile is not None or not score:
            raise ValueError("isolated layer comparison")
        if layer_width==6:
            env["PUPS_BATCH_LAYER"]="1"
    binary="./test-layer-branches" if layer_width is not None else "./test-branches"
    if profile is not None:
        if profile not in (0,1) or score:
            raise ValueError("one cache policy")
        binary="./test-profile"
        env["PUPS_PROFILE"]=str(profile)
    result=subprocess.run([binary,"../source","..","mock",str(n),str(cap),*files],
                          env=env,capture_output=True)
    if result.returncode:
        raise RuntimeError(result.returncode,result.stderr[-140:])
    header,*body=map(json.loads,result.stdout.splitlines())
    if (header["console_qualified"] or len(body)%2 or len(expected)!=len(files)
            or header.get("layer_chunks")!=layer_width):
        raise ValueError("unexpected lab output")
    cursor=n*40*256
    previous=header["prefix_expert_bytes"]
    runs=[]
    i=0
    for j,(f,control) in enumerate(zip(files,expected,strict=True)):
        size=f.stat().st_size//4
        scores=[]
        points=[]
        while i<len(body) and body[i]["branch"]==j:
            meta,p=body[i:i+2]
            if (meta["step"]!=len(points) or p["positions"]!=size+len(points)
                    or p["console_qualified"] or p["expert_bytes_total"]<previous):
                raise ValueError("sequence")
            scores.append(meta["scores_sha256"])
            points.append(p)
            i+=2
        if not 1<=len(points)<=cap:
            raise ValueError("step count")
        digest=sha256("".join(scores).encode()).hexdigest()
        ids=[p["top5"][0] for p in points]
        if digest!=control["scores_sha256"] or ("ids" in control and ids!=control["ids"]):
            raise ValueError(("logit mismatch",j))
        end=cursor+(size-n+len(points)-1)*40*256
        rank_hash=sha256(result.stderr[cursor:end]).hexdigest()
        if "ranks" in control and control["ranks"]!=rank_hash:
            raise ValueError(("route mismatch",j))
        cursor=end
        first=points[0]["expert_bytes_total"]
        last=points[-1]["expert_bytes_total"]
        runs.append(dict(scores_sha256=digest,ids=ids,positions=size,rank_sha256=rank_hash,
                         prompt_ms=points[0]["step_ms"],decode_ms=round(sum(p["step_ms"] for p in points[1:]),3),
                         prompt_bytes=first-previous,decode_bytes=last-first,peak_kib=points[-1]["peak_kib"]))
        previous=last
    if i!=len(body) or cursor!=len(result.stderr):
        raise ValueError("trailing or incomplete data")
    return dict(**header,prefix=n,expert_bytes=previous,queries=runs)


def negatives(tmp):
    cases={}
    a=tmp/"good"
    b=tmp/"other"
    a.write_bytes(struct.pack("<ii",21,22))
    for label,other,code,why,extra in [
        ("different",[20,22],3,b"branch prefix identity",{}),
        ("empty_suffix",[21],3,b"branch length",{}),
        ("invalid",[21,-1],3,b"branch token",{}),
        ("hot_at_start",[21,21],40,b"",dict(TEST_HOT="1")),
        ("hot_before_second",[21,21],40,b"admission withdrawn",dict(PUPS_BRANCH_TRIP="1")),
    ]:
        b.write_bytes(struct.pack(f"<{len(other)}i",*other))
        r=subprocess.run(["./test-branches","../source","..","mock","1","1",a,b],
                         capture_output=True,env={**os.environ,**extra})
        emitted=r.stdout.count(b'"top5"')
        if r.returncode!=code or why not in r.stderr or emitted!=int(label=="hot_before_second"):
            raise ValueError((label,r.returncode,r.stderr[-120:],emitted))
        cases[label]=dict(exit=code,emitted=emitted)
    return cases


def run(evidence,score=False):
    encode,_=render(Path("../source"))
    directory=json.loads((evidence/"memory/directory.json").read_text())
    roles=json.loads((evidence/"cycles/snapshot.json").read_text())
    data=dict(scope="Strix lab. One trusted batch, greedy. Synthetic admission. No PS4.",
              continuous=score,binary=sha256(Path("test-branches").read_bytes()).hexdigest(),console_qualified=False)
    with tempfile.TemporaryDirectory(dir=".") as scratch:
        tmp=Path(scratch)
        data["refusals"]=negatives(tmp)
        files=[]
        controls=[]
        for c,r in zip(baseline(),directory["results"],strict=True):
            ids=encode(c["content"])
            raw=struct.pack(f"<{len(ids)}I",*ids)
            if sha256(raw).hexdigest()!=r["run"]["prompt_sha256"]:
                raise ValueError("prompt")
            path=tmp/str(c["i"])
            path.write_bytes(raw)
            files.append(path)
            controls.append(r["run"])
        for n in (directory["split"],0):
            data[f"directory_{n}"]=trial(files,n,64,controls,score)
            print("directory",n,data[f"directory_{n}"]["expert_bytes"],flush=True)
        files=[Path(f"role-{r}.u32") for r in ROLES]
        controls=[]
        for r in ROLES:
            ref=roles["roles"][r]["fresh"]
            controls.append(dict(scores_sha256=ref["all_logits_sha256"],
                                 ranks=ref["continuation_ranks_sha256"]))
        data["roles"]=trial(files,roles["prefix_tokens"],roles["steps"],controls,score)
        print("roles",data["roles"]["expert_bytes"],flush=True)
    return data


if __name__=="__main__":
    import sys
    result=run(Path(sys.argv[1]),score=bool(os.getenv("PUPS_BRANCH_SCORE")))
    with Path(sys.argv[2]).open("x") as f:
        json.dump(result,f,indent=2)
        f.write("\n")
