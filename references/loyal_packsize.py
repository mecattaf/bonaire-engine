# SPDX-License-Identifier: GPL-3.0-only
"""In-memory lossless framing probe. No sidecars or compressed files written."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time

import numpy as np

from references import loyal_dialect as lx
from references.loyal_pair.compare import QWEN, require
from references.loyal_pair.lexical import Rows

SMALL = lx.PAGE
LARGE = 32*SMALL


def measure(frames, width, level, codec):
    """Count complete independent frames, testing byte identity on every decode."""
    size = fallback = aligned = fits = count = decoded = encoded = 0
    for frame in frames:
        require(len(frame)==width,'partial frame')
        start = time.process_time_ns()
        encoded_frame = codec.compress(frame,level=level)
        encoded += time.process_time_ns()-start
        start = time.process_time_ns()
        restored = codec.decompress(encoded_frame)
        decoded += time.process_time_ns()-start
        require(restored==frame,'non-identical roundtrip')
        n = len(encoded_frame)
        fits += int(n<width)
        size += n
        fallback += min(n,width)
        aligned += min(width,((n+SMALL-1)//SMALL)*SMALL)
        count += 1
    require(count>0,'empty sample')
    return dict(frames=count, smaller_frames=fits, bytes_in=count*width, bytes_zstd=size,
                bytes_with_raw_fallback=fallback, bytes_aligned_with_fallback=aligned,
                encode_cpu_ns=encoded, decode_cpu_ns=decoded)


def bench(windows, codec, widths=(SMALL,LARGE)):
    def frames(width):
        for buf in windows:
            for i in range(0,len(buf),width):
                yield buf[i:i+width]
    results = {}
    for width in widths:
        for level in (3,15):
            results[f'{width}-{level}'] = measure(frames(width),width,level,codec)
    return dict(sha256=sha256(b''.join(windows)).hexdigest(),tests=results)


def pages(fd,hashes,start,count):
    buf = os.pread(fd,count*SMALL,start*SMALL)
    require(len(buf)==count*SMALL,'truncated Engram pages')
    for j in range(count):
        ref = (start+j)*32
        require(sha256(buf[j*SMALL:(j+1)*SMALL]).digest()==hashes[ref:ref+32],'bad page')
    return buf


def sample(verified,fd,hashes):
    """One or two windows per plane per shard. Rotate across the shard extent."""
    trits,scales,prepared = [],[],[]
    for s in range(lx.SHARDS):
        buf = verified(f'lookup/{s:03}.tern')
        require(len(buf)==lx.TRITS+2*lx.ROWS,'wrong ternary layout')
        # One per half of the trit plane and one in the scale plane.
        rank = (s*73+19)%lx.SHARDS
        for half in (0,1):
            start = (half*lx.SHARDS+rank)*(lx.TRITS-LARGE)//(2*lx.SHARDS)
            trits.append(buf[start:start+LARGE])
        start = lx.TRITS+2*(rank*(2*lx.ROWS-LARGE)//(2*lx.SHARDS))
        scales.append(buf[start:start+LARGE])
        # Each window is globally aligned and entirely inside its logical shard.
        lo = (s*lx.PAGES+31)//32
        hi = ((s+1)*lx.PAGES)//32
        block = lo+rank*(hi-lo)//lx.SHARDS
        prepared.append(pages(fd,hashes,block*32,32))
    return dict(published_trits=trits,published_scales=scales,prepared=prepared)


def bf16(path,proofs,model):
    """One 1 MiB payload from each of eight evenly spaced original tensors."""
    original = Rows(path,proofs,model)
    prior = json.loads((lx.EV/'lexical/study.json').read_text())
    require(original.proofs==prior['proof_sha256'],'different BF16 audit')
    windows = []
    for shard in range(8,128,16):
        key = lx.BASE+f'layers.1.ple.ple_embedding.ngram_embedding.shard_{shard}.weight'
        file = original.index[key]
        reader = original.files[file]
        reader.get(key,kind='BF16',shape=(lx.ROWS,lx.WIDTH))
        offset = reader.start+reader.meta[key]['data_offsets'][0]+(lx.ROWS//2-2048)*256
        with (path/file).open('rb') as f:
            buf = os.pread(f.fileno(),1<<20,offset)
        require(len(buf)==1<<20,'short BF16 sample')
        windows.append(buf)
    original.unchanged()
    return windows


def role_groups():
    metadata = json.loads((lx.EV/'dialect/study.json').read_text())['metadata']
    params = [np.asarray(metadata[k],dtype=np.int64) for k in ('multipliers','head_sizes','offsets')]
    native = json.loads((lx.EV/'native/final.json').read_text())
    result = {}
    for role in lx.ROLES:
        data = json.loads((lx.EV/f'roles/{role}.json').read_text())
        prompt = data['prefix_ids']+data['suffix_ids']
        rows = lx.ngram_ids(prompt+data['generated_ids'],*params)
        batches = lx.page_requests(rows,len(prompt))
        require(sum(map(len,batches))*SMALL==native['roles'][role]['engram_bytes'],'page count drift')
        split = (len(prompt)+63)//64
        result[role] = dict(prompt=batches[:split],feedback=batches[split:])
    return result


def cold(groups):
    individual = sum(len(set(group)) for group in groups)
    merged = sum(len({p//32 for p in group}) for group in groups)
    unique = {p for group in groups for p in group}
    return dict(pages=individual,blocks=merged,bytes_4k=individual*SMALL,bytes_128k=merged*LARGE,
                distinct_pages=len(unique),distinct_blocks=len({p//32 for p in unique}),
                tie_ratio=individual/(merged*32) if merged else None)


def weighted(a,b):
    # The sample over-represents the separate scale plane. Reweight by
    # actual plane lengths, ignoring final short frames of whole shards.
    total = lx.TRITS+2*lx.ROWS
    return {k:(lx.TRITS*(a[k]/a['bytes_in'])+2*lx.ROWS*(b[k]/b['bytes_in']))/total
            for k in ('bytes_zstd','bytes_with_raw_fallback','bytes_aligned_with_fallback')}


def blocks(root):
    """Compress each actual 128 KiB unit once, then apply observed request counts."""
    from collections import Counter
    from compression import zstd
    roles = role_groups()
    counts = [Counter(b for groups in role.values() for g in groups for b in {p//32 for p in g})
              for role in roles.values()]
    all_blocks = sorted(set().union(*counts))
    hashes = (root/'pages/pages.sha256').read_bytes()
    require(sha256(hashes).hexdigest()==lx.TABLE_SHA256,'bad checksum table')
    totals = {str(level):dict(zstd_bytes=0,raw_fallback_bytes=0,aligned_bytes=0,
                              aligned_bytes_with_indefinite_per_role_cache=0,
                              encode_cpu_ns_unique=0,decode_cpu_ns_unique=0)
              for level in (3,15)}
    checksum = sha256()
    with (root/'pages/engram.bin').open('rb') as f:
        for index in all_blocks:
            buf = pages(f.fileno(),hashes,index*32,32)
            checksum.update(buf)
            repeat = sum(count[index] for count in counts)
            readers = sum(index in count for count in counts)
            for level,t in totals.items():
                m = measure([buf],LARGE,int(level),zstd)
                t['zstd_bytes'] += repeat*m['bytes_zstd']
                t['raw_fallback_bytes'] += repeat*m['bytes_with_raw_fallback']
                t['aligned_bytes'] += repeat*m['bytes_aligned_with_fallback']
                t['aligned_bytes_with_indefinite_per_role_cache'] += readers*m['bytes_aligned_with_fallback']
                t['encode_cpu_ns_unique'] += m['encode_cpu_ns']
                t['decode_cpu_ns_unique'] += m['decode_cpu_ns']
    return dict(scope='Authenticated prepared 128 KiB units, in-memory only. One compression per '
                      'unique unit. Reweight by request multiplicity after deduplication per batch.',
                loyal=lx.REVISION,zstd=list(zstd.zstd_version_info),
                unique_blocks=len(all_blocks),cold_blocks=sum(sum(c.values()) for c in counts),
                blocks_per_role_cache=sum(map(len,counts)),sha256=checksum.hexdigest(),levels=totals)


def study(root,original):
    from compression import zstd
    verified,_ = lx.metadata(root/'source')
    hashes = (root/'pages/pages.sha256').read_bytes()
    require(sha256(hashes).hexdigest()==lx.TABLE_SHA256,'bad checksum table')
    roles = role_groups()
    prompts = [g for role in roles.values() for g in role['prompt']]
    feedback = [g for role in roles.values() for g in role['feedback']]
    ordered = [p for role in roles.values() for phase in role.values() for g in phase for p in g]
    with (root/'pages/engram.bin').open('rb') as f:
        samples = sample(verified,f.fileno(),hashes)
        # Repeated requests count repeatedly, as in the cold traffic calculation.
        cache = {p:pages(f.fileno(),hashes,p,1) for p in sorted(set(ordered))}
    if original:
        samples['qwen_bf16'] = bf16(*original,json.loads(verified('pack.json')))
    results = {k:bench(v,zstd) for k,v in samples.items()}
    results['actual_requests'] = bench([cache[p] for p in ordered],zstd,(SMALL,))
    estimates = {k:weighted(a,results['published_scales']['tests'][k])
                 for k,a in results['published_trits']['tests'].items()}
    replay = dict(prompt=cold(prompts),feedback=cold(feedback),all=cold(prompts+feedback),
                  by_role={r:cold(v['prompt']+v['feedback']) for r,v in roles.items()})
    return dict(scope='Strix single-process in-memory Zstd frames. No model, filesystem or PS4 changes.',
                loyal=lx.REVISION,qwen=QWEN if original else None,python=sys.version.split()[0],
                zstd=list(zstd.zstd_version_info),samples=results,weighted_published_ratio=estimates,
                replay=replay)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('prepared',type=Path)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--cold-blocks',action='store_true')
    modes.add_argument('--bf16',nargs=2,type=Path,metavar=('ORIGINAL','RECEIPTS'))
    args = parser.parse_args()
    report = blocks(args.prepared) if args.cold_blocks else study(args.prepared,args.bf16)
    print(json.dumps(report,indent=2,allow_nan=False))
