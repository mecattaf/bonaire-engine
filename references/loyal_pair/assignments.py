"""How closely do the shipped code assignments follow the original Qwen magnitudes?

Read-only diagnostics. These probes cannot distinguish retraining from a
different objective or a different checkpoint, and never output new weights.
"""
import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import numpy as np

from engines.loyal.prepare import verify, REVISION
from references.loyal_pair.compare import SHARDS, INDEX, QWEN, digest, require, TensorFile

DIGITS = (np.arange(243)[:,None]//np.array([1,3,9,27,81])%3-1).astype("i1")


def decode(raw, start, n):
    first, phase = divmod(start,5)
    packed = raw.reshape(-1)[first:first+(phase+n+4)//5]
    return DIGITS[packed].reshape(-1)[phase:phase+n]


def rows(x):
    return (x.astype("<u4") << 16).view("<f4").astype(np.float64)


def transform(x,signs):
    y = x.reshape(-1,512).copy()
    for i in range(9):
        pair = y.reshape(-1,2,1<<i)
        a = pair[:,0].copy()
        pair[:,0] += pair[:,1]
        pair[:,1] = a - pair[:,1]
    return y.reshape(x.shape)*signs/np.sqrt(512.)


def support(x, t):
    nz = t != 0
    z = abs(x)
    smallest = np.min(np.where(nz,z,np.inf),axis=1)
    largest = np.max(np.where(nz,-np.inf,z),axis=1)
    return dict(blocks=len(x), values=x.size, nonzero=int(nz.sum()),
                wrong_sign=int(np.count_nonzero(x*t<0)),
                tied_zero=int(np.count_nonzero(nz & (x==0))),
                magnitude_ordered=int(np.count_nonzero(smallest>=largest)))


def lexical(x,t,s):
    require(np.all(np.isfinite(s) & (s>=1e-8)), "unexpected lexical scale")
    # For any fixed nonzero count k the best equal-step approximation
    # to the original row keeps its k largest magnitudes with their signs.
    # Projection energy is (sum of top k magnitudes)^2 / k. Compare the
    # released support, count and scale with this diagnostic envelope.
    meta = support(x,t)
    magnitudes = np.sort(abs(x),axis=1)[:,::-1]
    energy = np.cumsum(magnitudes,axis=1)**2/np.arange(1,x.shape[1]+1)
    peak = energy.max(axis=1)
    count = (t!=0).sum(axis=1)
    dot = (x*t).sum(axis=1)
    least = dot/np.maximum(count,1)
    y = s[:,None]*t
    err = ((x-y)**2).sum()
    nearest = np.sign(x)*(abs(x)>s[:,None]/2)
    boundary = abs(x)==s[:,None]/2
    exact = (abs(x-y) <= abs(x-nearest*s[:,None]))
    meta.update(original_energy=float((x*x).sum()), actual_sse=float(err),
                best_row_sse=float((x*x).sum()-peak.sum()),
                count_optimal=int(np.count_nonzero((count>0)&
                    np.isclose(energy[np.arange(len(x)),count-1],peak,atol=1e-14,rtol=1e-10))),
                closest_at_scale=int(exact.sum()), threshold_ties=int(boundary.sum()),
                scale_nearest_fp16=int(np.count_nonzero(least.astype("<f2")==s)))
    return meta


def grid(x,t,scale,code):
    # Fixed after exploring the first 4,096 layer-zero down blocks.
    # This is conditional on the published support and scale. Never
    # substitute this decision rule for the stored two-bit indices.
    unit = (np.abs(x)*(t!=0)).reshape(-1,4).sum(axis=1)
    count = (t.reshape(-1,4)!=0).sum(axis=1)
    mean = unit.reshape(-1,64).sum(axis=1)/172
    require(np.all(mean>0) and np.all(scale>0), "invalid expert group")
    offset = unit/np.maximum(count,1)-np.repeat(mean,64)
    cuts = np.array([[0,0,0],[-.375,.075,.675],[-.225,.075,.525],
                     [-.225,.075,.375],[-.225,.075,.375]])[count]
    observed = 1.02*offset/np.repeat(scale,64)
    predicted = (observed[:,None]>cuts).sum(axis=1)
    predicted[count==0] = 1
    errors = predicted!=code
    near = np.min(abs(observed[:,None]-cuts),axis=1)
    factor = scale/mean
    return dict(quartets=len(unit),grid_errors=int(errors.sum()),
                empty_errors=int(np.count_nonzero(errors & (count==0))),
                away_from_boundary=int(np.count_nonzero(errors & (near>1e-5))),
                exact_blocks=int(np.count_nonzero(~errors.reshape(-1,64).any(axis=1))),
                scale_over_mean=float(factor.sum()), scale_over_mean_sq=float((factor**2).sum()))


def routed(x,t,scale,code,levels):
    blocks = x.reshape(-1,256)
    t = t.reshape(-1,256)
    meta = support(blocks,t)
    units = t.reshape(-1,4)
    count = (units!=0).sum(axis=1)
    mult = np.clip(1+levels[None,:]/np.sqrt(np.maximum(1,count)[:,None]),.125,2.)
    product = (x.reshape(-1,4)*units).sum(axis=1)
    choices = mult*scale.reshape(-1,1).repeat(64,axis=0)
    error = choices**2*count[:,None]-2*choices*product[:,None]
    actual = error[np.arange(len(count)),code]
    picked = mult[np.arange(len(count)),code]
    trits = units*picked[:,None]
    base = trits.reshape(-1,256)
    denom = np.maximum(1e-30,np.square(base).sum(axis=1))
    least = np.sum(blocks*base,axis=1)/denom
    meta.update(grid(blocks,t,scale,code))
    meta.update(quartets_used=int((count>0).sum()),
                nearest_code_used=int(np.count_nonzero((count>0)&
                    np.isclose(error.min(axis=1),actual,atol=1e-14,rtol=1e-10))),
                blocks_with_84_zeros=int(np.count_nonzero((t==0).sum(axis=1)==84)),
                scale_nearest_fp16=int(np.count_nonzero(least.astype("<f2")==scale)),
                original_energy=float(np.square(blocks).sum()),
                actual_sse=float(np.square(blocks-base*scale[:,None]).sum()))
    return meta


def windows(total, n):
    # Four nonoverlapping windows, offsets chosen before inspecting values.
    require(4*n<=total,"window too large")
    return [int((total-n)*fraction/3) for fraction in range(4)]


def slice_bf16(path, shard, data):
    # Explicit bounded requests avoid one remote page fault per 4 KiB
    # and avoid pulling unused rows through sequential readahead.
    start = data.ctypes.data - shard.buf.ctypes.data
    require(data.flags.c_contiguous and data.dtype == np.uint16 and
            0 <= start <= shard.buf.nbytes-data.nbytes,"invalid original window")
    with path.open("rb",buffering=0) as f:
        os.posix_fadvise(f.fileno(),0,0,os.POSIX_FADV_RANDOM)
        raw = os.pread(f.fileno(),data.nbytes,start)
    require(len(raw)==data.nbytes,"short original window")
    return rows(np.frombuffer(raw,dtype="<u2").reshape(data.shape))


def experiment(a):
    path = a.original/"model.safetensors.index.json"
    require(digest(path)==INDEX and verify(a.source)==149,"unverified inputs")
    index = json.loads(path.read_bytes())["weight_map"]
    p = json.loads((a.source/"pack.json").read_bytes())
    main = [TensorFile(a.source/name) for name in p["files"] if name.startswith("experts-")]
    extra = [TensorFile(a.source/name) for name in p["files"] if name.startswith("expert-steps-")]
    require(len(main)==len(extra)==4,"expected four expert parts")
    by_file = defaultdict(list)
    for name in list(p["lookup"])+list(p["expert_shapes"]):
        by_file[index[name]].append(name)
    totals = defaultdict(lambda: defaultdict(float))
    for file,names in sorted(by_file.items()):
        proof = json.loads((a.receipts/(file+".json")).read_bytes())
        require(proof["qwen_sha256"]==SHARDS[file] and proof["loyal"]==REVISION,"unverified file")
        path = a.original/file
        st = path.stat()
        require(not path.is_symlink() and not (st.st_mode&0o222)
                and set(names)<=proof["tensors"].keys(),"read-only verified original required")
        shard = TensorFile(path)
        for name in names:
            orig = shard.get(name,"BF16")
            if name in p["lookup"]:
                n,w = orig.shape
                data = np.memmap(a.source/p["lookup"][name],"u1","r")
                step = data[(n*w+4)//5:].copy().view("<f2").astype(np.float64)
                for j in windows(n,512):
                    t = decode(data,j*w,512*w).reshape(512,w)
                    m = lexical(slice_bf16(path,shard,orig[j:j+512]),t,step[j:j+512])
                    for k,v in m.items():
                        totals["lookup"][k]+=v
                continue
            _,n,w = orig.shape
            signs = np.array(p["signs"][str(w)])
            levels = np.array(p["levels"])
            for part,(weights,ratio) in enumerate(zip(main,extra,strict=True)):
                raw = weights.get(name+".trits")
                half = weights.get(name+".scale")
                codes = ratio.get(name+".ratio").reshape(-1)
                # Same expert number within each quarter, varying row positions.
                for local,j in zip((0,21,42,63),windows(n,64),strict=True):
                    x = slice_bf16(path,shard,orig[64*part+local,j:j+64])
                    y = transform(x,signs)
                    off = (local*n+j)*w
                    t = decode(raw,off,64*w)
                    scalars = half[local*n+j:local*n+j+64].astype(np.float64).ravel()
                    packed = codes[off//16:(off+64*w)//16]
                    code = ((packed[:,None] >> np.arange(0,8,2))&3).reshape(-1)
                    m = routed(y,t,scalars,code,levels)
                    for k,v in m.items():
                        totals[name.split(".")[-1]][k]+=v
                    if not name.startswith("model.language_model.layers.0."):
                        for k,v in m.items():
                            totals["experts_except_layer_zero"][k]+=v
        end = path.stat()
        require((st.st_ino,st.st_size,st.st_ctime_ns)==(end.st_ino,end.st_size,end.st_ctime_ns),
                "source changed during measurement")
        print(file,flush=True)
    return dict(scope="Stratified original BF16 weight geometry at published codes and scales. "
                      "Reuses verified receipts on immutable shards. No runtime ablation. FP64 math before output rounding.",
                qwen=QWEN,loyal=REVISION,groups=totals,console_qualified=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("original","source","receipts","out"):
        p.add_argument(key,type=Path)
    opt = p.parse_args()
    data = experiment(opt)
    with opt.out.open("x") as f:
        json.dump(data,f,indent=2,allow_nan=False)
        f.write("\n")
