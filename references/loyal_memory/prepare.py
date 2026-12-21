"""Prepare one repeatable change-impact exercise from verified, static call relationships.

Every query provides two candidate locations. Selection of the graph slice sees
both candidates but never the desired answer. This is a retrieval/reading probe.
"""
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3

# Six single-hop pairs plus two two-hop pairs, tested both ways.
PAIRS={
    "kythe":[((505,9),(687,12)),((244,15),(2518,14)),((2746,7),(2785,7)),
             ((383,31),(710,35))],
    "clang":[((132,21),(148,19)),((148,40),(151,38)),((37,22),(170,22)),
             ((121,13),(129,42))],
}
REVISIONS={"kythe":"26056edfc953b5d4ea0ed8e94db072caa7f7d4c7",
           "clang":"85248336684ca28e0c2c5ca3793bfc66df551d67"}
DIGESTS={"clang":"09eb095b0bc7660db9955675262c1d64ee10a46e06d95bf88a2abab8222bbb2e",
         "kythe":"3fb1907326c7e22e21e3def5bd4756c92a1ec051a8d27347772ab05da2ed3dd1"}
PROCEDURE=("Review static calls. Each row gives the call site and the declaration it targets. "
           "For two hops, follow the target to a call made by that function. "
           "Return only the requested call site line number.")
MODES=("none","text","slice","map")


def node(n):
    return n["path"],n["line"],n["signature"],n["symbol"]


def spot(n):
    return f'{Path(n["path"]).name}:{n["line"]}'


def short(e):
    c=e["callsite"]
    return (f'{spot(c)}:{c["column"]} in {spot(e["caller"])} '
            f'-> {spot(e["callee"])} {e["callee"]["symbol"].replace("#type.",".")}')


def get_edges(data,group):
    if data["revision"]!=REVISIONS[group]:
        raise ValueError("unrecognized source revision")
    if group=="kythe" and data["entries_sha256"]!="b87d3173919ff73e4999b1ca747365f1536b5642ea4c2e137f31ec9a730b0d27":
        raise ValueError("unrecognized index")
    path="kythe/typescript/indexer.ts" if group=="kythe" else "engines/loyal/pups/trial.cpp"
    edges=data["edges"]
    if len({(e["callsite"]["path"],e["callsite"]["start"]) for e in edges})!=len(edges):
        raise ValueError("ambiguous site")
    def select(pos,hops):
        found=[e for e in edges if e["callsite"]["path"]==path and
               (e["callsite"]["line"],e["callsite"]["column"])==pos]
        if len(found)!=1:
            raise ValueError("missing or ambiguous site")
        chain=[found[0]]
        if hops==2:
            follow=[e for e in edges if node(e["caller"])==node(found[0]["callee"])]
            if not follow:
                raise ValueError("missing continuation")
            chain.extend(follow)
        return chain
    families=[]
    for i,coords in enumerate(PAIRS[group]):
        hops=2 if i==3 else 1
        left,right=[select(pos,hops) for pos in coords]
        targets=[]
        for chain in (left,right):
            if hops==1:
                targets.append(chain[0]["callee"])
            else:
                # Take the last distinct call in source order (lookupUtf8 also constructs Scanner).
                targets.append(max(chain[1:],key=lambda e:e["callsite"]["start"])["callee"])
        for j,t in enumerate(targets):
            paths=[node(x["callee"]) for x in (right if j==0 else left)[hops-1:]]
            if node(t) in paths or spot(t) in [spot(x["callee"]) for x in (right if j==0 else left)[hops-1:]]:
                raise ValueError("nonunique target")
        families.append((hops,coords,targets,left+right))
    return Path(path).name,families


def packets(data,group):
    file,families=get_edges(data,group)
    all_rows=sorted({short(e) for *_,items in families for e in items})
    db=sqlite3.connect(":memory:")
    try:
        db.execute("CREATE VIRTUAL TABLE refs USING fts5(body)")
        db.executemany("INSERT INTO refs VALUES(?)",[(s,) for s in sorted({short(e) for e in data["edges"]})])
        for i,(hops,coords,targets,edges) in enumerate(families):
            slice_rows=sorted({short(e) for e in edges})
            for j,t in enumerate(targets):
                a,b=(f"{l}:{c}" for l,c in coords)
                question=(f"Which call in {file}, {a} or {b}, reaches the changed declaration "
                          f"{spot(t)} in exactly {hops} {'hop' if hops==1 else 'hops'}? Reply with the line number only.")
                expr=" OR ".join('"'+x+'"' for x in sorted(set(re.findall(r"[a-z0-9]+",question.lower()))))
                ranked=db.execute("SELECT body FROM refs WHERE refs MATCH ? ORDER BY bm25(refs),body LIMIT ?",
                                  (expr,len(slice_rows))).fetchall()
                choices=dict(none=[],text=sorted(r[0] for r in ranked),slice=slice_rows,map=all_rows)
                yield dict(group=group,family=i,question=question,expected=str(coords[j][0]),
                           options=[str(c[0]) for c in coords],rows=choices)
    finally:
        db.close()


def prompt(task,mode):
    return PROCEDURE+"\n"+"\n".join(task["rows"][mode])+"\n"+task["question"]


def plans(folder,group):
    if group not in DIGESTS:
        raise ValueError("unapproved fixture")
    with (folder/group/"cards.json").open("rb") as f:
        raw=f.read(128*1024+1)
    if len(raw)>128*1024 or sha256(raw).hexdigest()!=DIGESTS[group]:
        raise ValueError("changed graph")
    tasks=list(packets(json.loads(raw),group))
    return dict(revision=REVISIONS[group],cards_sha256=sha256(raw).hexdigest(),
                procedure=PROCEDURE,tasks=tasks)
