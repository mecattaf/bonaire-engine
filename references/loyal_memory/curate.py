"""Cross-check curation on a fixed corpus. Online calls go only to the loopback encoder."""
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

import numpy as np
from references.loyal_memory.catalog import CASES, DOCS, ROOT, REV
from references.loyal_memory.encode import INSTRUCTION, MODEL, identity, embed
from references.loyal_memory.rank import lexical, fusion, write_index
from references.loyal_memory.bank import chunks, overlap, texts_for

# Authored from source excerpts by a separate reader who did not see the study or cards.
BLIND=[
 "Why do I see a jump at chunk boundaries in Bonaire’s dilated convolution, and which input samples should survive each update?",
 "How does fetch turn packed engram records into embedding values, and where does it get the starting digit and scale for each block?",
 "How does layer 1 decide how much of the lexical embedding to add to each head’s hidden state?",
 "What makes revoked() stop a run even when nobody explicitly requested a shutdown?",
 "Why doesn't budget() raise the memory allowance when the latest telemetry reports more free memory?",
 "Why would Bonaire reject a model file that I can open and read from the shell?",
 "Why might snapshot reject a saved prefix after I rebuild the executable or change the prefill chunk size?",
 "How does Bonaire save and restore the attention cache and index when the prefix length isn't divisible by four?",
 "How does prepare decide which cached experts are first in line for eviction when decoding starts?",
 "How does unpack apply the block scales as it converts quantized weights to floats?",
 "Why does embed produce four identical slices from a single token’s input row?",
 "When can layer 1 start fetching lexical records and embeddings for the next prefill chunk, and what makes that prefetch exceed its budget?",
]
# A second reader had seen some of the first questions. These ask for different details.
DETAIL=[
 "When I change the dilation, which history slot gets paired with filter coefficient j*4+2?",
 "If a packed lexical row begins partway through a byte, where does the decoder get the starting digit offset?",
 "Do the four heads each consume a separate value vector or reuse the same token slice?",
 "What happens if the recorded issue time is ahead of the current monotonic clock?",
 "If the sensor read fails during a budget refresh, what happens before the memory allowance can be updated?",
 "Can a model input be a symlink to a regular file of exactly the expected size?",
 "Why would restoring a snapshot fail after giving its file a second hard link?",
 "For a saved prefix of seven tokens, how many bytes of KV data are transferred per attention layer?",
 "What range can half take as I change the expert cache limit during prompt admission?",
 "How does one unaligned SIMD load supply all four groups of output floats in unpack?",
 "Where in the input-row buffer do the quantized embedding bytes begin relative to the scales?",
 "Which conditions trigger the prefetch budget failure once the next token batch is nonempty?",
]


def annotate(rows):
    for i,anchor,text in rows:
        descriptions=[p for _,loc,_,p in DOCS if overlap(anchor,ROOT+loc)]
        yield i,anchor,"\n".join(descriptions+[text])


def new_inputs(rows):
    changed=[x[2] for x,y in zip(annotate(rows),rows,strict=True) if x!=y]
    texts=changed+[INSTRUCTION+q for q in BLIND+DETAIL]
    return texts,sha256(json.dumps([REV,MODEL,texts]).encode()).hexdigest()


def read(path,signature,n):
    with np.load(path,allow_pickle=False) as data:
        if data["identity"].item()!=signature:
            raise ValueError("encoder identity mismatch")
        v=data["vectors"].astype(np.float64)
    if v.shape!=(n,4096) or not np.isfinite(v).all() or np.any(np.linalg.norm(v,axis=1)==0):
        raise ValueError("invalid study vectors")
    return v


def evaluate(db,rows,v,qvec):
    labels={i:a for i,a,t in rows}
    keys=list(labels)
    if len(labels)!=len(rows):
        raise ValueError("duplicate key")
    z=v/np.linalg.norm(v,axis=1,keepdims=True)
    scores=(qvec/np.linalg.norm(qvec,axis=1,keepdims=True))@z.T
    result={}
    for g,(tag,questions) in enumerate([("design",[q for _,q,_ in CASES]),("blind",BLIND),("detail",DETAIL)]):
        result[tag]={}
        for j,(q,(name,_,_)) in enumerate(zip(questions,CASES,strict=True)):
            target=next(ROOT+a for k,a,_,_ in DOCS if k==name)
            sim=scores[g*12+j]
            direct=[r["id"] for r in lexical(db,q)]
            dense=[keys[i] for i in sorted(range(len(keys)),key=lambda i:(-sim[i],keys[i]))[:20]]
            individual={}
            for method,order in [("lexical",direct),("dense",dense),("hybrid",fusion(direct,dense)[:20])]:
                hit=next((k for k,i in enumerate(order,1) if overlap(labels[i],target)),0)
                individual[method]=dict(rank=hit,first=order[0] if order else None)
            result[tag][name]=individual
    return result


def summarize(rows):
    return {group:{m:[sum(0<t[m]["rank"]<=k for t in items.values()) for k in (1,3,5)]
                   for m in ("lexical","dense","hybrid")} for group,items in rows.items()}


def build(root,folder):
    rows=list(chunks(root))
    annotations=list(annotate(rows))
    changes=[i for i,(a,b) in enumerate(zip(rows,annotations,strict=True)) if a!=b]
    cards=[(name,ROOT+loc,text) for name,loc,_,text in DOCS]
    full=read(folder/"full.npz",texts_for(rows)[1],len(rows)+24)
    small=read(folder/"vectors.npz",identity(),len(cards)+12)
    extras=read(folder/"cross.npz",new_inputs(rows)[1],len(changes)+24)
    queries=np.vstack([small[len(cards):],extras[len(changes):]])
    raw=full[:len(rows)]
    joined=raw.copy()
    joined[changes]=extras[:len(changes)]
    code=[i for i,(_,a,_) in enumerate(rows) if a.startswith(ROOT)]
    modes=[
        ("raw",rows,raw),("code",[rows[i] for i in code],raw[code]),
        ("annotated",annotations,joined),
        ("supplemented",rows+cards,np.vstack([raw,small[:len(cards)]])),
        ("curated",cards,small[:len(cards)])]
    matrices={k:sha256(v.astype("<f4").tobytes()).hexdigest()
              for k,v in (("full",full),("cards",small),("cross",extras))}
    result=dict(revision=REV,matrices=matrices,new_inputs_sha256=new_inputs(rows)[1],changes=len(changes),modes={})
    import tempfile
    for name,documents,matrix in modes:
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"refs.db"
            write_index(path,documents)
            db=sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True)
            receipts=evaluate(db,documents,matrix,queries)
            db.close()
        result["modes"][name]=dict(count=len(documents),hits=summarize(receipts),records=receipts)
    return result


if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("folder",type=Path)
    p.add_argument("--encode",action="store_true")
    args=p.parse_args()
    if args.encode:
        embed(args.folder/"cross.npz",*new_inputs(list(chunks(args.root))))
    else:
        print(json.dumps(build(args.root,args.folder),indent=2))
