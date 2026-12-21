"""An immutable project bank from 46 pinned public files. No writable index at query time."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3

from references.loyal_memory.catalog import CASES, DOCS, REV, ROOT
from references.loyal_memory.rank import lexical, fusion, write_index

GUIDES=[
    ("ADMISSION","What is missing from the network host that prevents starting the console test?"),
    ("AIO","How much did overlapping digest verification with reads help with the expert replay?"),
    ("CODEBOOK","Why do I need to preserve the magnitude selector if the sign is stored already?"),
    ("GATES","If two stories end in the same thirteen tokens, does the lexical contribution agree?"),
    ("INDEX","How many sampled queries selected identical token sets in the sparse selector comparison?"),
    ("PAIR","How many refinement passes reproduce the table scales?"),
    ("REPLICAS","Do four consoles distribute one graph or do they each have independent state?"),
    ("SATA","Does the boot flag that disables SATA hide the Sony hard disk on this unit?"),
    ("SKY2","Does concentrating network interrupts on a core always mean we should move CPU workers away?"),
    ("STORAGE","How many network requests can one expert require under the previous root mount?"),
    ("THERMAL","Would the existing governor have intervened before reaching the temperature cutoff?"),
    ("WIDTH","When lookup rows fit on a page, did changing the precision change the page count?"),
]


def queries():
    loc={i:ROOT+s for i,s,*_ in DOCS}
    for key,q,_ in CASES:
        yield key,q,loc[key]
    for slug,q in GUIDES:
        yield slug,q,f"docs/PUPS-{slug}.md#L3-L3"


def chunks(root):
    manifest=json.loads(Path(__file__).with_name("sources.json").read_bytes())
    for name,digest in manifest.items():
        path=root/name
        if not path.is_file() or path.stat().st_size>65536:
            raise ValueError("missing or oversized file "+name)
        raw=path.read_bytes()
        if sha256(raw).hexdigest()!=digest:
            raise ValueError("wrong revision "+name)
        lines=raw.decode().splitlines()
        if name.endswith(".md"):
            spans=[]
            start=None
            for i,line in enumerate(lines+[""]):
                if start is not None and (not line or i-start>=6):
                    spans.append((start,i))
                    start=None
                if line and start is None:
                    start=i
        else:
            spans=[(i,min(i+12,len(lines))) for i in range(0,len(lines),8)]
        for a,b in spans:
            body="\n".join(lines[a:b]).strip()
            if name.endswith(".md"):
                body=re.sub(r"\[([^\]]+)\]\([^)]*\)",r"\1",body)
            if len(body)<20:
                continue
            anchor=f"{name}#L{a+1}-L{b}"
            # Keep source references precise, splitting long lines only for encoding.
            for j in range(0,len(body),900):
                yield anchor+f"@{j}",anchor,Path(name).name+"\n"+body[j:j+900]


def build(root,path):
    write_index(path,chunks(root))


def overlap(anchor,target):
    def parse(value):
        file,span=value.split("#L")
        return file,*map(int,span.split("-L"))
    file,a,b=parse(anchor)
    other,c,d=parse(target)
    return file==other and a<=d and b>=c


def texts_for(rows):
    from references.loyal_memory.encode import INSTRUCTION, MODEL
    inputs=[r[2] for r in rows]+[INSTRUCTION+q for i,q,t in queries()]
    return inputs,sha256(json.dumps([REV,MODEL,inputs]).encode()).hexdigest()


def evaluate(db,rows,vectors):
    import numpy as np
    _,identity=texts_for(rows)
    with np.load(vectors,allow_pickle=False) as data:
        if data["identity"].item()!=identity:
            raise ValueError("stale bank")
        v=data["vectors"].astype(np.float64)
        calls=json.loads(data["calls"].item())
    if not np.isfinite(v).all() or v.shape!=(len(rows)+len(list(queries())),4096):
        raise ValueError("vector shape")
    labels={i:a for i,a,t in rows}
    keys=list(labels)
    results=[]
    for i,q,target in queries():
        hits=[r["id"] for r in lexical(db,q)]
        results.append(dict(id=i,target=target,methods={"lexical":hits}))
    for width in (256,1024,4096):
        z=v[:,:width]
        norm=np.linalg.norm(z,axis=1,keepdims=True)
        if not (norm>0).all():
            raise ValueError("zero vector")
        z=z/norm
        for row,dists in zip(results,z[len(keys):]@z[:len(keys)].T,strict=True):
            ranks=row["methods"]
            dense=[keys[i] for i in sorted(range(len(keys)),key=lambda i:(-dists[i],keys[i]))[:20]]
            ranks[str(width)]=dense
            if width==4096:
                ranks["hybrid"]=fusion(ranks["lexical"],dense)[:20]
    for row in results:
        for method,ranking in row["methods"].items():
            first=next((k for k,i in enumerate(ranking,1) if overlap(labels[i],row["target"])),0)
            row["methods"][method]=dict(rank=first,top=ranking[:5])
    return dict(revision=REV,cards=len(rows),sqlite=sqlite3.sqlite_version,input_sha256=identity,
                vectors_sha256=sha256(v.astype("<f4").tobytes()).hexdigest(),
                calls=len(calls),seconds=round(sum(c["seconds"] for c in calls),4),
                tokens=sum(c["usage"]["prompt_tokens"] for c in calls),results=results)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("bank",type=Path)
    p.add_argument("root",type=Path)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--build",action="store_true")
    g.add_argument("--encode",type=Path)
    g.add_argument("--score",type=Path)
    args=p.parse_args()
    if args.build:
        build(args.root,args.bank)
    else:
        db=sqlite3.connect(args.bank.resolve().as_uri()+"?mode=ro",uri=True)
        rows=list(chunks(args.root))
        stored=db.execute("SELECT id,anchor,passage FROM cards JOIN source ON source.rowid=cards.rowid "
                          "WHERE revision=? ORDER BY cards.rowid",(REV,)).fetchall()
        if stored!=rows:
            raise ValueError("bank mismatch")
        if args.encode:
            from references.loyal_memory.encode import embed
            embed(args.encode,*texts_for(rows))
        else:
            print(json.dumps(evaluate(db,rows,args.score),indent=2))
        db.close()
