"""Pin every original Qwen BF16 shard, decode Loyal v2 by tensor, compare without edits."""
import argparse
import ctypes
import hashlib
import json
import math
from pathlib import Path
import struct
import numpy as np

from engines.loyal.prepare import verify, REVISION

QWEN = "c93e56b88723044caa5fb44d752795e41f7a0cc8"
SHARDS = json.loads(Path(__file__).with_name("shards.json").read_bytes())
INDEX = "0e83dee470bca51ebfd44394ac57cd7136e3ce497660af7c47c171348242e947"
DTYPES = {"BF16": "<u2", "F16": "<f2", "U8": "u1", "I64": "<i8"}
KINDS = ("unchanged_format", "u8", "lookup", "expert")
NAMES = ("n", "original_energy", "decoded_energy", "dot", "sse", "abs_error",
         "equal", "opposite_nonzero_sign", "decoded_zeros", "original_zeros",
         "lookup_rows", "row_cos_sum", "cos_below_half", "cos_below_80",
         "cos_at_least_90", "zero_norm")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


class TensorFile:
    def __init__(self, path):
        with path.open("rb") as f:
            n, = struct.unpack("<Q", f.read(8))
            require(1 < n < 16*1024**2, "invalid header")
            self.meta = json.loads(f.read(n))
            self.start = n+8
        self.buf = np.memmap(path, "u1", "r")

    def get(self, name, kind=None, shape=None):
        d = self.meta[name]
        fmt, dims = d["dtype"], d["shape"]
        a, b = d["data_offsets"]
        dtype = np.dtype(DTYPES[fmt])
        require((kind is None or fmt == kind) and (shape is None or list(shape) == dims)
                and 0 <= a < b <= len(self.buf)-self.start
                and all(type(n) is int and n > 0 for n in dims)
                and b-a == math.prod(dims)*dtype.itemsize, f"invalid {name}")
        return np.ndarray(buffer=self.buf, offset=self.start+a, dtype=dtype, shape=dims)


def summary(x):
    n, xx, yy, xy, sse, absolute, eq, opposite, zeros, orig_zeros, rows, cos, lo, mid, hi, empty = x
    require(np.isfinite(x).all() and n > 0, "nonfinite or missing data")
    result = dict(entries=int(n), original_energy=xx, decoded_energy=yy, sse=sse,
                  cosine=xy/math.sqrt(xx*yy) if xx*yy else None,
                  relative_l2=math.sqrt(sse/xx) if xx else None,
                  mae=absolute/n, equal=int(eq), sign_flips=int(opposite),
                  zeros=int(zeros), original_zeros=int(orig_zeros))
    if rows:
        result.update(rows=int(rows), row_cos_mean=cos/rows, below_50=int(lo),
                      below_80=int(mid), at_least_90=int(hi), zero_norm=int(empty))
    return result


class Compare:
    def __init__(self, source, lib):
        self.src = source
        self.p = json.loads((source / "pack.json").read_bytes())
        self.levels = np.asarray(self.p["levels"], dtype="<f4")
        self.signs = {int(k): np.asarray(v, dtype="<f4") for k,v in self.p["signs"].items()}
        require(self.levels.shape == (4,) and set(self.signs) == {512,2048,4096}
                and all(v.shape == (k,) and np.all(abs(v)==1) for k,v in self.signs.items()),
                "expert lookup layout")
        self.where = {}
        for file in self.p["files"]:
            asset = TensorFile(source / file)
            for name in asset.meta:
                self.where.setdefault(name, []).append(asset)
        self.fn = ctypes.CDLL(str(lib.resolve())).distances
        self.fn.argtypes = [ctypes.c_int, ctypes.c_size_t, ctypes.c_uint] + [ctypes.c_void_p]*7
        self.fn.restype = None

    def native(self, kind, x, codes, scale=None, ratios=None, width=0):
        n = x.size
        require(x.dtype == np.uint16 and x.flags.c_contiguous, "BF16 original required")
        if kind == 0:
            require(codes.shape == x.shape and codes.dtype == np.uint16, "BF16 copy shape")
        else:
            require(kind in (1,2,3) and codes.dtype == np.uint8 and scale.dtype == np.float16
                    and codes.size == (n if kind == 1 else (n+4)//5)
                    and scale.size*(256 if kind == 3 else 128) == n, "invalid planes")
            if kind == 3:
                require(width in (512,2048) and n % width == 0 and ratios.dtype == np.uint8
                        and ratios.size*16 == n, "invalid expert geometry")
        out = np.zeros(((n+65535)//65536, 16), dtype=np.float64)
        args = (x, codes, scale, ratios, self.levels, self.signs.get(width), out)
        require(all(a is None or a.flags.c_contiguous and a.flags.aligned for a in args), "layout")
        self.fn(kind,n,width,*(None if a is None else a.ctypes.data for a in args))
        totals = out.sum(axis=0)
        require(totals[0]==n and np.isfinite(totals).all(), "reduction error")
        return totals

    def compare(self, name, x):
        if name in self.p["lookup"]:
            r, w = self.p["lookup_shape"]
            data = np.memmap(self.src/self.p["lookup"][name], "u1", "r")
            size = (r*w+4)//5
            require(w == 128 and x.shape == (r,w) and len(data)==size+2*r, "lookup shape")
            return "lookup", self.native(2,x,data[:size],data[size:].copy().view("<f2"))
        if name in self.p["expert_shapes"]:
            require(list(x.shape)==self.p["expert_shapes"][name] and x.shape[0]==256,"expert shape")
            _, r, w = x.shape
            total = np.zeros(16)
            for i,(shard,ratio) in enumerate(zip(self.where[name+".trits"],self.where[name+".ratio"],
                                                 strict=True)):
                require(shard.get(name+".shape","I64",[2]).tolist()==[r*64,w],"expert part")
                total += self.native(3,x[i*64:(i+1)*64],shard.get(name+".trits","U8"),
                                     shard.get(name+".scale","F16"),ratio.get(name+".ratio","U8"),w)
            require(total[0]==x.size,"incomplete expert")
            return "expert", total
        if name in self.where:
            small = self.where[name][0].get(name,shape=x.shape)
            require(x.dtype == small.dtype,"wrong small dtype")
            if x.dtype == np.int64:
                require(np.array_equal(x,small),"changed n-gram addressing")
                return "integer", None
            return "unchanged_format", self.native(0,x,small)
        require(list(x.shape)==self.p["shapes"][name],"shared weight shape")
        shared = self.where[name+".q"][0]
        return "u8", self.native(1,x,shared.get(name+".q","U8"),shared.get(name+".s","F16"))


def audit(a):
    index = a.original/"model.safetensors.index.json"
    require(digest(index)==INDEX,"wrong Qwen index")
    q = json.loads(index.read_bytes())["weight_map"]
    require(verify(a.source)==149,"Loyal source files")
    c = Compare(a.source,a.lib)
    keep = c.p["weight_map"]
    require(len(keep)==1102 and set(keep)<=set(q) and set(q.values())==set(SHARDS),"key set")
    a.output.mkdir(exist_ok=True)
    for filename, sha in SHARDS.items():
        path = a.original/filename
        saved = a.output/(filename+".json")
        if not path.is_file() or saved.exists():
            continue
        require(digest(path)==sha,filename)
        print("verified",filename,flush=True)
        original = TensorFile(path)
        keys = sorted(k for k in keep if q[k]==filename)
        records = {}
        for name in keys:
            x = original.get(name)
            group, raw = c.compare(name,x)
            records[name] = dict(group=group, count=int(x.size), raw=None if raw is None else raw.tolist())
        result = dict(qwen_sha256=sha, loyal=REVISION, lib_sha256=digest(a.lib), tensors=records)
        with saved.open("x") as f:
            json.dump(result,f)
        print("compared",filename,len(records),flush=True)
    if a.final:
        results = {}
        for filename, sha in SHARDS.items():
            d = json.loads((a.output/(filename+".json")).read_bytes())
            require(d["qwen_sha256"]==sha and d["loyal"]==REVISION and d["lib_sha256"]==digest(a.lib)
                    and set(d["tensors"])=={k for k in keep if q[k]==filename},"missing comparison")
            results.update(d["tensors"])
        return summarize(results)


def summarize(results):
    groups = {}
    detail = {}
    integers = 0
    for name in sorted(results):
        record = results[name]
        key = record["group"]
        if key == "integer":
            integers += record["count"]
            continue
        raw = np.array(record["raw"])
        detail[name] = dict(group=key,**summary(raw))
        groups.setdefault(key,np.zeros(16))[:] += raw
    require(integers==35 and len(results)==1102 and sum(x[0] for x in groups.values())==55518065792,
            "incomplete checkpoint")
    return dict(qwen=QWEN, loyal=REVISION, tensors=len(results), integer_values_equal=integers,
                scope="All retained tensor names, BF16 checkpoint against packed reconstruction. "
                      "Signed FWHT followed by BF16 rounding for experts. No hardware quality estimate.",
                console_qualified=False, groups={k:summary(v) for k,v in groups.items()}, detail=detail)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("original","source","lib","output"):
        p.add_argument(key,type=Path)
    p.add_argument("--final",type=Path)
    a = p.parse_args()
    result = audit(a)
    if result:
        with a.final.open("x") as f:
            json.dump(result,f,indent=2,allow_nan=False)
            f.write("\n")
