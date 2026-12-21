# SPDX-License-Identifier: GPL-3.0-only
"""Replay real Loyal row addresses through alternate byte geometries only.
No quantizer, candidate weights, tensor substitutions or console interaction.
"""
import argparse
from collections import deque
from hashlib import sha256
import json
import os
from pathlib import Path
import statistics
import time

import numpy as np

from references import loyal_dialect as lx
from references.loyal_packsize import pages
from references.loyal_pair.compare import QWEN, require
from references.loyal_pair.lexical import Rows

P = lx.PAGE
CACHE = 296960
N = lx.SHARDS*lx.ROWS
# For the illustrative widths, each group of 32 or 128 values gets a
# two-byte scale. The table contains one 128-value row per indexed ID.
WIDTH = {'loyal_raw':32, 'loyal_prepared':32, 'bf16_native':256, 'bf16_aligned':256,
         'q4_row':66, 'q8_row':130, 'q4_group':72, 'q8_group':136,
         'q4_group_paged':72, 'q8_group_paged':136}


def offsets(source, path, proofs):
    """Only headers and the verified index, no BF16 payload access."""
    verified,_ = lx.metadata(source)
    raw = Rows(path,proofs,json.loads(verified('pack.json')))
    prior = json.loads((lx.EV/'lexical/study.json').read_text())
    require(prior['proof_sha256']==raw.proofs,'wrong comparison proofs')
    table = []
    for shard in range(lx.SHARDS):
        name = lx.BASE+f'layers.1.ple.ple_embedding.ngram_embedding.shard_{shard}.weight'
        file = raw.index[name]
        reader = raw.files[file]
        d = reader.meta[name]
        start,end = d['data_offsets']
        require(d['dtype']=='BF16' and d['shape']==[lx.ROWS,128] and
                0<=start<end<=len(reader.buf)-reader.start and end-start==lx.ROWS*256,
                'wrong original tensor layout')
        table.append([int(file.split('-')[1]),reader.start+start])
    raw.unchanged()
    return table


def span(file,first,length):
    """An address is (file ordinal, aligned page number)."""
    return tuple((file,i) for i in range(first//P,(first+length-1)//P+1))


def locate(model,row,table):
    require(0<=row<N,'invalid row')
    shard,i = divmod(row,lx.ROWS)
    width = WIDTH[model]
    if model=='loyal_prepared':
        return ((0,lx.page_id(row)),)
    if model=='loyal_raw':
        begin = i*128//5
        end = ((i+1)*128+4)//5
        return span(shard,begin,end-begin)+span(shard,lx.TRITS+i*2,2)
    if model=='bf16_native':
        file,start = table[shard]
        return span(file,start+i*width,width)
    if model.endswith('_paged'):
        return ((0,row//(P//width)),)
    return span(0,row*width,width)


def layout(model):
    width = WIDTH[model]
    if model.startswith('loyal_'):
        payload = 16*(128/5+2)
        extent = (lx.TRITS+lx.ROWS*2)*lx.SHARDS if model=='loyal_raw' else P*lx.PAGES*lx.SHARDS
    else:
        payload = width*16
        extent = width*N
        if model.endswith('_paged'):
            capacity = P//width
            extent = (N+capacity-1)//capacity*P
    set_bytes = 4*(width+4)+1
    max_sets = CACHE//set_bytes
    sets = 1<<(max_sets.bit_length()-1)
    return dict(packet_bytes=width,payload_per_token=payload,table_bytes=extent,
                fixed_sets=sets, fixed_cache_bytes=sets*set_bytes, fixed_rows=sets*4,
                dense_sets=max_sets,dense_rows=max_sets*4,dense_cache_bytes=max_sets*set_bytes,
                same_rows_bytes=2048*set_bytes)


def inputs():
    meta = json.loads((lx.EV/'dialect/study.json').read_text())['metadata']
    params = [np.asarray(meta[k],dtype=np.int64) for k in ('multipliers','head_sizes','offsets')]
    result = {}
    for role in lx.ROLES:
        data = json.loads((lx.EV/f'roles/{role}.json').read_text())
        prompt = data['prefix_ids']+data['suffix_ids']
        rows = lx.ngram_ids(prompt+data['generated_ids'],*params).tolist()
        n = len(prompt)
        result[role] = dict(prompt=[rows[i:min(i+64,n)] for i in range(0,n,64)],
                            feedback=[[token] for token in rows[n:]])
    return result


def filtered(roles,sets):
    """Fix admission order to the prepared-page reader, even for controls."""
    require(sets>=0,'invalid set count')
    result = {}
    for role,phases in roles.items():
        cache = [deque(maxlen=4) for _ in range(sets)]
        def bucket(row):
            return cache[(((row*2654435761)&0xffffffff)*sets)>>32]
        result[role] = {}
        for phase,batches in phases.items():
            groups = []
            for batch in batches:
                missed = {r for token in batch for r in token if not sets or r not in bucket(r)}
                # The stable order for a tied page follows the input sequence.
                unique = dict.fromkeys(r for token in batch for r in token if r in missed)
                ordered = sorted(unique,key=lx.page_id)
                if sets:
                    for row in ordered:
                        bucket(row).append(row)
                groups.append(ordered)
            result[role][phase] = groups
    return result


def traffic(model,roles,table):
    mapped = {}
    aggregate,all_pages = {},set()
    sequence = []
    by_role = {}
    for role,phases in roles.items():
        role_pages = set()
        by_role[role] = {}
        for phase,batches in phases.items():
            phase_pages = set()
            requests = 0
            stats = aggregate.setdefault(phase,dict(requests=0,distinct_per_role=0,miss_rows=0,
                                                     extra_page_spans=0,pages=set()))
            for batch in batches:
                needed = set()
                for row in batch:
                    if row not in mapped:
                        mapped[row] = locate(model,row,table)
                    pages_for_row = mapped[row]
                    needed.update(pages_for_row)
                    stats['extra_page_spans'] += len(pages_for_row)-1
                requests += len(needed)
                stats['miss_rows'] += len(batch)
                phase_pages.update(needed)
                sequence.extend(sorted(needed))
            stats['requests'] += requests
            stats['pages'].update(phase_pages)
            stats['distinct_per_role'] += len(phase_pages)
            by_role[role][phase] = requests
            role_pages.update(phase_pages)
        by_role[role]['distinct'] = len(role_pages)
        all_pages.update(role_pages)
    for stats in aggregate.values():
        stats['distinct_union'] = len(stats.pop('pages'))
    return dict(phases=aggregate,roles=by_role,requests=len(sequence),bytes=len(sequence)*P,
                distinct_union=len(all_pages),distinct_per_role=sum(d['distinct'] for d in by_role.values())),sequence


def replay(table):
    roles = inputs()
    cached = {}
    summary,sequences = {},{}
    for model in WIDTH:
        model_info = layout(model)
        for key,size in [('no_cache',0),('same_rows',2048),('fixed_bytes',model_info['fixed_sets']),
                         ('dense_bytes',model_info['dense_sets'])]:
            if size not in cached:
                cached[size] = filtered(roles,size)
            model_info[key],seq = traffic(model,cached[size],table)
            if key=='fixed_bytes':
                sequences[model] = seq
        summary[model] = model_info
    native = json.loads((lx.EV/'native/final.json').read_text())['roles']
    item = summary['loyal_prepared']['fixed_bytes']
    for role,phase in item['roles'].items():
        require(P*(phase['prompt']+phase['feedback'])==native[role]['engram_bytes'],'native drift')
    return summary,sequences


def check_pages(root,sequence):
    hashes = (root/'pages/pages.sha256').read_bytes()
    require(sha256(hashes).hexdigest()==lx.TABLE_SHA256,'bad digest table')
    with (root/'pages/engram.bin').open('rb') as f:
        for _,page in sorted(set(sequence)):
            pages(f.fileno(),hashes,page,1)
    return len(set(sequence))


def bench(sequences):
    """Warm synthetic pages in Linux memfd. No cold media or real weight bytes."""
    size = 16384
    require(all(len(set(seq))<=size for seq in sequences.values()),'extend synthetic store')
    # Preserve the equality and temporal locality of addresses. Use the same
    # seeded permutation per layout to avoid assigning consecutive physical slots.
    shuffled = np.random.default_rng(42).permutation(size).tolist()
    jobs = {}
    for name,seq in sequences.items():
        index = dict(zip(sorted(set(seq)),shuffled))
        jobs[name] = [index[key] for key in seq]
    fd = os.memfd_create('synthetic-pages',os.MFD_CLOEXEC)
    try:
        hashes = []
        for i in range(size):
            page = i.to_bytes(4,'little')*(P//4)
            require(os.write(fd,page)==P,'short synthetic page')
            hashes.append(sha256(page).digest())

        def trial(job):
            before = time.perf_counter_ns()
            for page in job:
                require(sha256(os.pread(fd,P,page*P)).digest()==hashes[page],'readback mismatch')
            return time.perf_counter_ns()-before

        for job in jobs.values():
            trial(job)
        timing = {k:[] for k in jobs}
        names = list(jobs)
        for i in range(len(names)):
            for name in names[i:]+names[:i]:
                timing[name].append(trial(jobs[name]))
        return {name:dict(wall_ns=values,median_ns=statistics.median(values))
                for name,values in timing.items()}
    finally:
        os.close(fd)


def study(root,path,proofs):
    table = offsets(root/'source',path,proofs)
    layouts,sequences = replay(table)
    checked = check_pages(root,sequences['loyal_prepared'])
    return dict(scope='Identical Loyal IDs, alternative offsets and sizes only. No quantization. '
                      'Warm Linux memfd pread and SHA-256 on synthetic bytes. No PS4 inference.',
                loyal=lx.REVISION,qwen=QWEN,native_file_and_byte_offsets=table,
                fixed_row_cache_budget=CACHE,checked_prepared_pages=checked,
                layouts=layouts,warm_synthetic_64mib=bench(sequences))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('prepared','original','proofs'):
        parser.add_argument(key,type=Path)
    args = parser.parse_args()
    print(json.dumps(study(args.prepared,args.original,args.proofs),indent=2,allow_nan=False))
