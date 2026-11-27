#!/usr/bin/env python3
"""Compare matched GRW1 control runs, preserving token and F32-bit identity.

Full F32 rows are optional at the first divergent position. Missing rows stay
explicit; top-64 values cannot substitute for full-vocabulary KL.
"""
from __future__ import annotations
import argparse
import array
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bench.results import validate_run
from bench.run import validate_identity

class ComparisonError(ValueError): pass

def tokens(path):
    data=path.read_bytes()
    if len(data)%4:raise ComparisonError("token file is truncated")
    return struct.unpack("<%dI"%(len(data)//4),data)

def digests(path):
    rows={}
    for line in path.read_text().splitlines():
        row=json.loads(line);pos=row.get("position");sha=row.get("sha256");top=row.get("top64")
        if not isinstance(pos,int) or pos<0 or pos in rows or not isinstance(sha,str) or not re.fullmatch(r"[0-9a-f]{64}",sha):
            raise ComparisonError("invalid or duplicate logit digest")
        if not isinstance(top,list) or len(top)!=64:raise ComparisonError("missing top64")
        for pair in top:
            if not isinstance(pair,list) or len(pair)!=2 or not isinstance(pair[0],int) or pair[0]<0 or not isinstance(pair[1],(int,float)) or not math.isfinite(pair[1]):
                raise ComparisonError("invalid top64 pair")
        rows[pos]=row
    if not rows:raise ComparisonError("no logit digest evidence")
    return rows

def row_bytes(root,prompt,pos):
    for name in ("logits.%s.%d.f32"%(prompt,pos),"logits.%d.f32"%pos):
        raw=root/"parity"/name
        if raw.is_file():return raw.read_bytes()
        compressed=raw.with_suffix(".f32.zst")
        if compressed.is_file():
            zstd=shutil.which("zstd")
            if not zstd:raise ComparisonError("zstd is required for supplied compressed rows")
            return subprocess.check_output([zstd,"-d","--stdout","--",str(compressed)])
    return None

def row_metrics(a,b):
    if len(a)!=len(b) or not a or len(a)%4:raise ComparisonError("full logit row shape differs")
    x,y=array.array("f"),array.array("f");x.frombytes(a);y.frombytes(b)
    if sys.byteorder!="little":x.byteswap();y.byteswap()
    if any(not math.isfinite(v) for v in (*x,*y)):raise ComparisonError("full row contains non-finite values")
    max_x,max_y=max(x),max(y)
    exp_x=[math.exp(v-max_x) for v in x]
    denom=math.fsum(exp_x)
    lse_x=max_x+math.log(denom)
    lse_y=max_y+math.log(math.fsum(math.exp(v-max_y) for v in y))
    kl=math.fsum((p/denom)*(float(a)-float(b)+lse_y-lse_x) for p,a,b in zip(exp_x,x,y))
    return {"max_abs_diff":max(abs(float(a)-float(b)) for a,b in zip(x,y)),"kl":max(0.0,kl),"vocab_rows":len(x)}

def compare(reference:Path,candidate:Path,prompt:str):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",prompt):raise ComparisonError("prompt must be a filename component")
    rr=json.loads((reference/"run.json").read_text());cr=json.loads((candidate/"run.json").read_text())
    validate_run(rr);validate_run(cr)
    mock = "mock" in (rr.get("provenance"), cr.get("provenance"))
    for key in ("kernels_sha256","text_sha256","model_idx_sha256","weights_sha256","prompt_sha256"):
        expected=rr["artifacts"].get(key)
        if expected is None or expected!=cr["artifacts"].get(key):raise ComparisonError("run artifact identity differs: "+key)
    mock = "mock" in (rr.get("provenance"), cr.get("provenance"))
    if not mock:
        for kind in ("rope", "tuning"):
            expected=rr["artifacts"].get(kind+"_sha256")
            if not isinstance(expected,str) or not re.fullmatch(r"[0-9a-f]{64}",expected) or expected!=cr["artifacts"].get(kind+"_sha256"):
                raise ComparisonError("exact input fixture identity differs: "+kind)
        for record in (rr, cr):
            try: validate_identity(record)
            except ValueError as exc: raise ComparisonError(str(exc)) from exc
            for key in ("hostname","cuh_model","southbridge","firmware","active_cu_number"):
                if record["unit"].get(key) is None:
                    raise ComparisonError("complete console identity required: " + key)
            if type(record["settings"].get("stop_tokens")) is not bool:
                raise ComparisonError("explicit stop policy required")
            for key in ("kv_codec","context_cap","mtp","temperature","seed"):
                if record["settings"].get(key) is None:
                    raise ComparisonError("complete comparison settings required: " + key)
    for key in ("kv_codec","context_cap","mtp","temperature","seed","stop_tokens"):
        if rr["settings"].get(key)!=cr["settings"].get(key):raise ComparisonError("run settings differ: "+key)
    for key in ("hostname","cuh_model","southbridge","firmware","active_cu_number"):
        if rr["unit"].get(key)!=cr["unit"].get(key):raise ComparisonError("same-console identity differs: "+key)
    if rr["settings"].get("mtp"):
        for key in ("mtp_weights_sha256", "mtp_idx_sha256"):
            expected=rr["artifacts"].get(key)
            if not isinstance(expected,str) or not re.fullmatch(r"[0-9a-f]{64}",expected) or expected!=cr["artifacts"].get(key):
                raise ComparisonError("MTP artifact identity differs: "+key)
    rt=tokens(reference/"parity"/("tokens.%s.u32"%prompt));ct=tokens(candidate/"parity"/("tokens.%s.u32"%prompt))
    rd=digests(reference/"parity"/("digests.%s.jsonl"%prompt));cd=digests(candidate/"parity"/("digests.%s.jsonl"%prompt))
    token_first=next((i for i,(a,b) in enumerate(zip(rt,ct)) if a!=b),None)
    if token_first is None and len(rt)!=len(ct):token_first=min(len(rt),len(ct))
    common=sorted(set(rd)&set(cd));missing=sorted(set(rd)^set(cd))
    digest_first=next((pos for pos in common if rd[pos]["sha256"]!=cd[pos]["sha256"]),None)
    if missing and (digest_first is None or missing[0]<digest_first):digest_first=missing[0]
    first=token_first
    top1=sum(rd[p]["top64"][0][0]==cd[p]["top64"][0][0] for p in common)
    exact=sum(rd[p]["sha256"]==cd[p]["sha256"] for p in common)
    equal=token_first is None and digest_first is None and not missing
    result={"schema_version":1,"criterion":"unchanged-control-bit-identity","passed_gate":False,
            "verdict":"bit-identity-pass" if equal else "bit-identity-fail","prompt_id":prompt,
            "first_divergence":first,"first_logit_divergence_position":digest_first,
            "token_agreement":sum(a==b for a,b in zip(rt,ct))/max(len(rt),len(ct),1),
            "top1_agreement":top1/len(common) if common else None,
            "digest_agreement":exact/max(len(rd),len(cd),1),"missing_positions":missing,
            "generated_tokens":{"reference":len(rt),"candidate":len(ct)},
            "max_abs_diff":None,"kl":None,"needs_full_rows":[],
            "provenance":"mock" if "mock" in (rr.get("provenance"),cr.get("provenance")) else "operator-results"}
    # Identical digests establish bit identity without loading full rows.
    if equal:result.update(max_abs_diff=0.0,kl=0.0)
    elif digest_first is not None and digest_first in rd and digest_first in cd:
        a=row_bytes(reference,prompt,digest_first);b=row_bytes(candidate,prompt,digest_first)
        if a is None or b is None:result["needs_full_rows"]=[digest_first]
        else:
            if hashlib.sha256(a).hexdigest()!=rd[digest_first]["sha256"] or hashlib.sha256(b).hexdigest()!=cd[digest_first]["sha256"]:
                raise ComparisonError("full-row bytes differ from recorded digest")
            result.update(row_metrics(a,b))
    return result,0 if equal else 10

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--reference",required=True,type=Path);p.add_argument("--candidate",required=True,type=Path)
    p.add_argument("--prompt",required=True);p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    try:result,code=compare(a.reference,a.candidate,a.prompt)
    except (OSError,ValueError,subprocess.CalledProcessError) as exc:
        print(str(exc),file=sys.stderr);return 20
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result["verdict"]);return code

if __name__=="__main__":raise SystemExit(main())
