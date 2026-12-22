# SPDX-License-Identifier: GPL-3.0-only
"""Compare bounded layer-major and ordinary runs after restoring router trace order."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import re

import numpy as np

from engines.loyal.plan import CONTEXT, EXPERTS, LAYERS, MIB, SLOT, TOP_K
from references.loyal_calculator import STOP
from references.loyal_memory.procedure import BINARY, sha

LAYER = '2f27c4ae7d368a96d506e7162e759b1e14831abf8e2f561292d918f047e74d3d'
CHUNK = 64
AVAILABLE = 5905580032


def check(ok):
    if not ok:
        raise ValueError('inconsistent layer-major comparison')


def decode(raw, length, width, feedback):
    """Normalize layer-major groups and variable-length tails to position-major order."""
    check(1 <= width <= CONTEXT//CHUNK and 1 <= length <= CONTEXT-feedback)
    check(raw.dtype == np.uint8 and raw.size == (length+feedback)*LAYERS*EXPERTS)
    raw = raw.reshape(-1,EXPERTS)
    ordered = np.empty((length+feedback,LAYERS,EXPERTS),np.uint8)
    pos = 0
    for start in range(0,length,CHUNK*width):
        n = min(CHUNK*width,length-start)
        end = pos+LAYERS*n
        ordered[start:start+n] = raw[pos:end].reshape(LAYERS,n,EXPERTS).transpose(1,0,2)
        pos = end
    ordered[length:] = raw[pos:].reshape(feedback,LAYERS,EXPERTS)
    for start in range(0,len(raw),4096):
        check((np.sort(raw[start:start+4096],axis=1)==np.arange(EXPERTS,dtype=np.uint8)).all())
    return ordered


def counts(ranks, length, width):
    """Count distinct required records once per chunk, group and entire prefill."""
    selected = ranks[:length,:,:TOP_K]
    seen = np.zeros((LAYERS,EXPERTS),bool)
    by_chunk = grouped = 0
    for start in range(0,length,width*CHUNK):
        group = np.zeros_like(seen)
        for offset in range(start,min(length,start+width*CHUNK),CHUNK):
            chunk = np.zeros_like(seen)
            chunk[np.arange(LAYERS)[:,None,None],selected[offset:offset+CHUNK].transpose(1,0,2)] = True
            by_chunk += int(chunk.sum())
            group |= chunk
        grouped += int(group.sum())
        seen |= group
    return by_chunk,grouped,int(seen.sum())


def inspect(directory, prefix, fixture):
    n = fixture['prompt']
    path = directory/f'{prefix}-{n}.jsonl'
    ranks = path.with_suffix('.ranks')
    header,*body = map(json.loads,path.read_bytes().splitlines())
    width = 1
    extra = 0
    if prefix not in ('cold','matched'):
        width = header['layer_chunks']
        extra = (width*2+4)*MIB
        check(not header['console_qualified'] and header['extra_bytes']==extra)
        header = body.pop(0)
    slots = header['slots']
    check(header['scope']=='Strix lab, synthetic telemetry' and header['chunk']==CHUNK
          and header['context']==CONTEXT and header['policy']==2 and header['depth']==4
          and not any(header[k] for k in ('direct','aio_overlap','excluded'))
          and 512 <= slots <= 4096 and slots*SLOT+(432+3008)*MIB+extra <= AVAILABLE)
    rows = body[1::2]
    check(len(rows)==fixture['output'] and len(body)==2*len(rows))
    sums = [r['scores_sha256'] for r in body[::2]]
    check(all(re.fullmatch('[a-f0-9]{64}',s) for s in sums))
    check(hashlib.sha256(''.join(sums).encode()).hexdigest()==fixture['scores_sha256'])
    for i,r in enumerate(rows):
        check(not r['console_qualified'] and r['positions']==n+i and
              (r['top5'][0] in STOP)==(i==len(rows)-1) and
              r['expert_bytes_total']==SLOT*(r['unique_total']-r['hits_total']))
    first,last = rows[0],rows[-1]
    check(last['engram_bytes_total']==fixture['engram_bytes'])
    feedback = len(rows)-1
    check(ranks.stat().st_size==(n+feedback)*LAYERS*EXPERTS)
    normalized = decode(np.fromfile(ranks,dtype=np.uint8),n,width,feedback)
    unique,union,floor = counts(normalized,n,width)
    fills = first['expert_bytes_total']//SLOT
    check(unique==first['unique_total'] and last['unique_total']==unique+feedback*LAYERS*TOP_K)
    check(floor<=fills<=union and (width*CHUNK<n or fills==floor))
    return dict(name=prefix,chunks=width,extra_bytes=extra,slots=slots,peak_kib=last['peak_kib'],
                positions=n,feedback=feedback,expert_bytes=last['expert_bytes_total'],
                prefill_fills=fills,decode_fills=last['expert_bytes_total']//SLOT-fills,
                cold_floor=floor,group_distinct=union,chunk_distinct=unique,
                eng_bytes=last['engram_bytes_total'],scores_sha256=fixture['scores_sha256'],
                ranks_sha256=hashlib.sha256(normalized).hexdigest(),
                raw_ranks_sha256=sha(ranks),trial_sha256=sha(path),prefill_ms=first['step_ms'],
                decode_ms=round(sum(r['step_ms'] for r in rows[1:]),3),
                prefill_blocked_ms=first['blocked_ms_total'])


def compare(folder, baseline, n, arms):
    check(platform.node()=='strix-coordinator' and sha(folder/'test-layer')==LAYER
          and sha(folder/'../toolstate/test-pups')==BINARY)
    header,*cases = map(json.loads,baseline.read_bytes().splitlines())
    check(not header['console_qualified'] and header['binary']==BINARY and header['output_limit']==64)
    fixture, = [r for r in cases if r['prompt']==n]
    check(fixture['grade']=='pass' and fixture['prompt_sha256']==sha(folder/f'{n}.u32'))
    check(arms[0]=='cold' and 'layer' in arms and len(arms)==len(set(arms)))
    rows = [inspect(folder,arm,fixture) for arm in arms]
    for key in ('ranks_sha256','scores_sha256','cold_floor','eng_bytes','chunk_distinct'):
        check(len({r[key] for r in rows})==1)
    check(next(r for r in rows if r['name']=='layer')['chunks']==(n+CHUNK-1)//CHUNK)
    check(len({r['slots'] for r in rows if r['name']!='cold'})==1)
    check('matched' in arms or len({r['slots'] for r in rows})==1)
    check(all(r['chunks']==1 for r in rows if r['name']=='small'))
    return dict(scope='Strix lab. One prompt, greedy feedback, synthetic lease. Logical reads.',
                console_qualified=False,stock=BINARY,layer=LAYER,input_sha256=fixture['prompt_sha256'],
                traced_rank_rows=(n+fixture['output']-1)*LAYERS,results=rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('window',type=Path)
    parser.add_argument('length',type=int)
    parser.add_argument('output',type=Path)
    parser.add_argument('arms',nargs='+',choices=('cold','small','layer','middle','matched'))
    opt=parser.parse_args()
    result=compare(opt.folder,opt.window,opt.length,opt.arms)
    with opt.output.open('x') as out:
        print(json.dumps(result,indent=2,allow_nan=False),file=out)
    print([(r['name'],r['prefill_fills'],r['decode_fills'],r['expert_bytes']) for r in result['results']])
