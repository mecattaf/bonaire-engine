"""Evaluate the frozen four-update lexical hypothesis. Counters only."""
import argparse
import ctypes
import json
from pathlib import Path
import numpy as np

from engines.loyal.prepare import verify, REVISION
from references.loyal_pair.compare import INDEX, SHARDS, QWEN, TensorFile, digest, require

FIELDS = ([f"scale_{i}" for i in range(6)] +
          ["mismatch_stored", "mismatch_before_round", "ties_stored", "kept",
           "rows_stored", "rows_before_round", "exact", "exact_before_round", "rows", "invalid"])


def library(lib):
    fn = ctypes.CDLL(str(lib.resolve())).diagnose
    fn.argtypes = [ctypes.c_size_t] + [ctypes.c_void_p]*4
    fn.restype = None
    return fn


def check(fn, original, data):
    n, w = original.shape
    size = (n*w+4)//5
    require(n and w == 128 and original.dtype == np.uint16 and data.dtype == np.uint8 and
            data.shape == (size+2*n,) and data.flags.c_contiguous and
            original.flags.c_contiguous and original.flags.aligned, "unexpected layout")
    steps = data[size:].copy().view("<f2")
    out = np.zeros(16,dtype=np.uint64)
    fn(n,original.ctypes.data,data.ctypes.data,steps.ctypes.data,out.ctypes.data)
    require(out[14] == n and not out[15], "invalid lexical data")
    return dict(zip(FIELDS,map(int,out),strict=True))


def run(a):
    index = a.original/"model.safetensors.index.json"
    require(digest(index)==INDEX and verify(a.source)==149,"invalid input")
    where = json.loads(index.read_bytes())["weight_map"]
    p = json.loads((a.source/"pack.json").read_bytes())
    fn = library(a.library)
    by_file = {}
    for name in p["lookup"]:
        by_file.setdefault(where[name],[]).append(name)
    report = {}
    a.work.mkdir(exist_ok=True)
    for file,names in sorted(by_file.items()):
        path = a.original/file
        receipt = a.work/(file+".json")
        if not receipt.exists():
            st = path.stat()
            require(not (st.st_mode&0o222) and not path.is_symlink() and digest(path)==SHARDS[file],
                    "wrong original shard")
            shard = TensorFile(path)
            detail = {}
            for name in names:
                x = shard.get(name,"BF16",p["lookup_shape"])
                raw = np.memmap(a.source/p["lookup"][name],"u1","r")
                detail[name] = check(fn,x,raw)
            end = path.stat()
            require((st.st_ino,st.st_size,st.st_ctime_ns)==(end.st_ino,end.st_size,end.st_ctime_ns),
                    "shard changed")
            with receipt.open("x") as f:
                json.dump(dict(library=digest(a.library),loyal=REVISION,original=SHARDS[file],
                               detail=detail),f)
        d = json.loads(receipt.read_bytes())
        require(d["library"]==digest(a.library) and d["loyal"]==REVISION and
                d["original"]==SHARDS[file] and set(d["detail"])==set(names),"stale receipt")
        report.update(d["detail"])
        print(file,sum(x["rows"] for x in report.values()),sum(x["exact"] for x in report.values()),flush=True)
    def total(items):
        return {k:sum(report[name][k] for name in items) for k in FIELDS}
    first = next(iter(p["lookup"]))
    totals = total(report)
    require(totals["rows"]==160003584 and len(report)==128,"missing lexical data")
    return dict(qwen=QWEN,loyal=REVISION,console_qualified=False,
                scope="Read-only test of a postulated assignment rule. Candidate chosen on the "
                      "first 8192 rows of the discovery shard. Independent check excludes that "
                      "entire shard. No secrets of the original training process assumed.",
                discovery=first, independent=total(set(report)-{first}), totals=totals, detail=report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("original","source","library","work","out"):
        p.add_argument(key,type=Path)
    opt = p.parse_args()
    result = run(opt)
    with opt.out.open("x") as f:
        json.dump(result,f,indent=2)
        f.write("\n")
