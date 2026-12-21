"""Query the pinned, immutable project bank. Optional loopback encoding on compute."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

from references.loyal_memory.catalog import REV
from references.loyal_memory.rank import lexical, validate_cards, fusion

EV=Path(__file__).resolve().parents[2]/"qualification/evidence/2026-12-21/loyal/rag"


def retrieve(folder,question,collection="cards",method="lexical",limit=3):
    if (collection not in ("cards","project") or method not in ("lexical","dense","hybrid")
            or not 1<=limit<=5 or not question.strip() or len(question)>512):
        raise ValueError("invalid query")
    cards=collection=="cards"
    file=folder/("bank.db" if cards else "full.db")
    db=sqlite3.connect(file.resolve().as_uri()+"?mode=ro",uri=True)
    try:
        db.execute("PRAGMA query_only=ON")
        if cards:
            validate_cards(db)
        hits=lexical(db,question)
        keys=[x["id"] for x in hits]
        if method!="lexical":
            import numpy as np
            import tempfile
            from references.loyal_memory.encode import embed,INSTRUCTION
            records=db.execute("""SELECT id,anchor,passage FROM cards JOIN source ON source.rowid=cards.rowid
                                WHERE revision=? ORDER BY cards.rowid""",(REV,)).fetchall()
            if cards:
                from references.loyal_memory.encode import identity
                expected=identity()
            else:
                from references.loyal_memory.bank import texts_for
                expected=texts_for(records)[1]
            study=json.loads((EV/("ranks.json" if cards else "full.json")).read_bytes())
            with np.load(folder/("vectors.npz" if cards else "full.npz"),allow_pickle=False) as data:
                mat=data["vectors"]
                if (data["identity"].item()!=expected or expected!=study["input_sha256"] or
                        sha256(mat.astype("<f4").tobytes()).hexdigest()!=study["vectors_sha256"]):
                    raise ValueError("unexpected project vectors")
                mat=mat[:len(records)].astype(np.float64)
            # Never include the stored study queries in the searchable corpus.
            with tempfile.TemporaryDirectory() as d:
                path=Path(d)/"q.npz"
                from contextlib import redirect_stdout
                import sys
                with redirect_stdout(sys.stderr):
                    embed(path,[INSTRUCTION+question],"one ephemeral query")
                with np.load(path,allow_pickle=False) as tmp:
                    query=tmp["vectors"][0].astype(np.float64)
            dot=(mat/np.linalg.norm(mat,axis=1,keepdims=True))@(query/np.linalg.norm(query))
            order=sorted(range(len(records)),key=lambda i:(-dot[i],records[i][0]))[:20]
            dense=[records[i][0] for i in order]
            keys=dense if method=="dense" else fusion(keys,dense)
        out=[]
        for k in keys:
            a,b,digest=db.execute("""SELECT anchor,passage,digest FROM cards JOIN source ON source.rowid=cards.rowid
                                    WHERE revision=? AND id=?""",(REV,k)).fetchone()
            if sha256(b.encode()).hexdigest()!=digest:
                raise ValueError("changed passage")
            # A matching Markdown title is a useful locator, but is no
            # evidence on its own. Preserve raw rankings in the study.
            if not cards and ".md#L" in a:
                body=b.partition("\n")[2].strip()
                if not body or body.startswith(("#","```")):
                    continue
            out.append(dict(id=k,anchor=a,body=b,sha256=digest))
            if len(out)==limit:
                break
        return dict(revision=REV,method=method,collection=collection,hits=out)
    finally:
        db.close()


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    p.add_argument("question")
    p.add_argument("--collection",choices=("cards","project"),default="cards")
    p.add_argument("--method",choices=("lexical","dense","hybrid"),default="lexical",
                   help="dense and hybrid send the question to the local Strix encoder")
    p.add_argument("--limit",type=int,default=3)
    print(json.dumps(retrieve(**vars(p.parse_args())),indent=2))
