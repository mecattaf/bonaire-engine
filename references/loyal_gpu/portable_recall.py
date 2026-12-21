"""Run a long prompt with native C routing, state, scheduling and HIP kernels."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

import numpy as np

from engines.loyal.plan import REVISION
from engines.loyal.prepare import verify
from references.loyal_gpu.device import Device
from references.loyal_gpu.portable import Native
from references.loyal_gpu.recall import ANSWER, prompt


def run(graph, tk, length):
    tokens, front, query = prompt(tk,length)
    start = time.perf_counter()
    for pos,tok in enumerate(tokens):
        _, scores = graph.step(pos,tok,head=pos+1==length)
        if pos in (0,15,63,2050,2051) or (pos+1)%256==0:
            print(pos+1,round(time.perf_counter()-start,2),list(map(int,graph.counters)),file=sys.stderr,flush=True)
    split = time.perf_counter()
    generated = []
    for pos in range(length,length+6):
        tok = int(np.argmax(scores))
        if tok in (248044,248046):
            break
        generated.append(tok)
        _, scores = graph.step(pos,tok)
    end = time.perf_counter()
    answer = tk.decode(generated)
    return dict(revision=REVISION, device=graph.dev.hip.name, prompt_tokens=length,
                total_positions=length+len(generated), prefix_length=front, query_start=query,
                greedy_ids=generated, response=answer, expected=ANSWER, exact_digits=answer.strip()==ANSWER,
                prompt_sha256=hashlib.sha256(np.asarray(tokens,dtype='<u4').tobytes()).hexdigest(),
                prefill_seconds=split-start,generation_seconds=end-split,
                expert_bytes=int(graph.counters[0]),engram_bytes=int(graph.counters[1]),
                calls=graph.sent, waits=graph.waits, modules=graph.dev.hashes,
                console_qualified=False, scope='Strix HIP, native BNE schedule, single repeated-filler prompt only')


if __name__ == '__main__':
    from tokenizers import Tokenizer
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('source','cache','lab'):
        p.add_argument(key,type=Path)
    p.add_argument('--length',type=int,default=16378)
    args=p.parse_args()
    if not 1<=args.length<=16378:
        p.error('requires six free positions')
    verify(args.source)
    tk=Tokenizer.from_file(str(args.source/'tokenizer.json'))
    dev=Device(args.lab,None)
    try:
        g=Native(dev,args.source,args.cache)
        try:
            print(json.dumps(run(g,tk,args.length),indent=2))
        finally:
            g.close()
    finally:
        dev.close()
