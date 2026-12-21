"""A frozen, self-contained lexical index and a separate Strix ranking study."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sqlite3

from references.loyal_memory.catalog import CASES, DOCS, ROOT, REV


def build(path):
    write_index(path,((name,ROOT+loc,text) for name,loc,_,text in DOCS))


def write_index(path,rows):
    path.touch(exist_ok=False)
    db = sqlite3.connect(path)
    try:
        db.execute("CREATE TABLE source(revision TEXT NOT NULL, id TEXT PRIMARY KEY, anchor TEXT, digest TEXT)")
        db.execute("CREATE VIRTUAL TABLE cards USING fts5(passage)")
        with db:
            for i,(name,loc,body) in enumerate(rows,1):
                db.execute("INSERT INTO source VALUES(?,?,?,?)",
                           (REV,name,loc,hashlib.sha256(body.encode()).hexdigest()))
                db.execute("INSERT INTO cards(rowid,passage) VALUES(?,?)",(i,body))
    except BaseException:
        db.close()
        path.unlink()
        raise
    finally:
        db.close()


def lexical(db,query,revision=REV):
    # Single immutable source revision. Bind syntax as data, quote each term.
    terms = list(dict.fromkeys(re.findall(r"[^\W_]+",query.lower())))[:64]
    if not terms:
        return []
    expr = " OR ".join('"'+term+'"' for term in terms)
    hits = db.execute("""SELECT id,anchor,passage,digest FROM cards
                      JOIN source ON source.rowid=cards.rowid
                      WHERE cards MATCH ? AND revision=? ORDER BY bm25(cards),id LIMIT 20""",
                      (expr,revision)).fetchall()
    if any(hashlib.sha256(row[2].encode()).hexdigest()!=row[3] for row in hits):
        raise ValueError("passage changed")
    return [dict(id=i,anchor=a,body=b) for i,a,b,_ in hits]


def fusion(*lists):
    scores = {}
    for ranking in lists:
        if len(set(ranking))!=len(ranking):
            raise ValueError("duplicate document")
        for r,i in enumerate(ranking[:20],1):
            scores[i]=scores.get(i,0)+1/(60+r)
    return sorted(scores,key=lambda i:(-scores[i],i))


def metrics(rows):
    out={}
    for method in rows[0]["ranks"]:
        pos = []
        for row in rows:
            ranks=row["ranks"][method]
            pos.append(1+ranks.index(row["target"]) if row["target"] in ranks else 0)
        out[method]=dict(ranks=pos,hits=[sum(0<p<=k for p in pos) for k in (1,3,5)],
                         mrr=sum(1/p for p in pos if p)/len(pos))
    return out


def validate_cards(db):
    stored=db.execute("""SELECT revision,id,anchor,passage,digest FROM cards JOIN source
                         ON source.rowid=cards.rowid ORDER BY cards.rowid""").fetchall()
    expected=[(REV,i,ROOT+loc,text,hashlib.sha256(text.encode()).hexdigest())
              for i,loc,_,text in DOCS]
    if stored!=expected:
        raise ValueError("unexpected card set")


def study(db,path):
    validate_cards(db)
    import numpy as np
    from references.loyal_memory.encode import identity
    with np.load(path,allow_pickle=False) as data:
        if data["identity"].item()!=identity():
            raise ValueError("wrong encoding inputs")
        v=data["vectors"].astype(np.float64)
        calls=json.loads(data["calls"].item())
    if v.shape!=(len(DOCS)+len(CASES),4096) or not np.isfinite(v).all():
        raise ValueError("invalid input vectors")
    names=[d[0] for d in DOCS]
    rows=[dict(target=i,ranks={"lexical":[x["id"] for x in lexical(db,q)]})
          for i,q,_ in CASES]
    for width in (128,256,512,768,1024,2048,4096):
        vec=v[:,:width]
        norm=np.linalg.norm(vec,axis=1,keepdims=True)
        if not (norm>0).all():
            raise ValueError("zero vector")
        z=vec/norm
        for row,sim in zip(rows,z[len(names):]@z[:len(names)].T,strict=True):
            ranks=row["ranks"]
            dense=sorted(names,key=lambda n:(-sim[names.index(n)],n))
            ranks[str(width)]=dense
            if width==4096:
                ranks["hybrid"]=fusion(ranks["lexical"],dense)
                row["cosines"]=dict(zip(names,sim.tolist()))
    return dict(revision=REV,calls=calls,sqlite=sqlite3.sqlite_version,input_sha256=identity(),
                vectors_sha256=hashlib.sha256(v.astype("<f4").tobytes()).hexdigest(),
                results=rows,metrics=metrics(rows))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("bank",type=Path)
    opt=p.add_mutually_exclusive_group(required=True)
    opt.add_argument("--build",action="store_true")
    opt.add_argument("--query")
    opt.add_argument("--vectors",type=Path)
    args=p.parse_args()
    if args.build:
        build(args.bank)
    else:
        db=sqlite3.connect(args.bank.resolve().as_uri()+"?mode=ro",uri=True)
        try:
            print(json.dumps(lexical(db,args.query) if args.query is not None else
                             study(db,args.vectors),indent=2))
        finally:
            db.close()
