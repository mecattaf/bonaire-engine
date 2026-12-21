"""Strix loopback encoding for the public study and opt-in queries."""
import hashlib
import json
from pathlib import Path
import time
import urllib.request

import numpy as np
from references.loyal_memory.catalog import DOCS, CASES

MODEL = "qwen3-embedding-8b"
INSTRUCTION = "Instruct: Given a coding problem, retrieve the engineering reference that helps answer it\nQuery: "


def inputs():
    return [d[3] for d in DOCS] + [INSTRUCTION + q for _,q,_ in CASES]


def identity():
    return hashlib.sha256(json.dumps([MODEL, inputs()]).encode()).hexdigest()


def encode(out):
    embed(out,inputs(),identity())


def embed(out,texts,checksum):
    vectors, receipts = [], []
    for i in range(0,len(texts),4):
        batch = texts[i:i+4]
        request = urllib.request.Request("http://127.0.0.1:8731/v1/embeddings",
            json.dumps(dict(model=MODEL,input=batch)).encode(),
            {"Content-Type":"application/json"})
        start = time.monotonic()
        with urllib.request.urlopen(request,timeout=600) as response:
            result = json.load(response)
        if result.get("model")!=MODEL:
            raise ValueError("unexpected embedding model")
        elapsed = time.monotonic()-start
        rows = sorted(result["data"],key=lambda x:x["index"])
        if [x["index"] for x in rows] != list(range(len(batch))):
            raise ValueError("unexpected embedding order")
        block = np.array([x["embedding"] for x in rows],dtype="<f4")
        if (block.shape != (len(batch),4096) or not np.isfinite(block).all()
                or not np.all(np.linalg.norm(block,axis=1)>0)):
            raise ValueError("invalid vector")
        receipts.append(dict(start=i,seconds=round(elapsed,4),model=result.get("model"),
                             usage=result.get("usage")))
        vectors.extend(block)
        print(receipts[-1],flush=True)
    with out.open("xb") as f:
        np.savez_compressed(f,vectors=np.stack(vectors),identity=checksum,
                            calls=json.dumps(receipts))


if __name__ == "__main__":
    import sys
    encode(Path(sys.argv[1]))
