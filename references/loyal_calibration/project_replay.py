# SPDX-License-Identifier: GPL-3.0-only
"""Replay 1,920-slot project runs from recorded ranks. No model or tool execution.

The verifier rewinds sequence state on rejected guesses. Expert scores and
residency keep evolving, including on discarded inputs and replayed rows.
"""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import struct

from engines.loyal.residency import replay as r
from engines.loyal.pups import verify_lab as v
from . import compact, nested, panel, summary
from .summary import require


class Cache:
    """Group admission in experts.h. One continuous cache across every project."""
    def __init__(self):
        self.decay = .5**(1 / min(32.,max(4.,1.5*nested.SLOTS/320.)))
        self.scores = [[0.]*r.EXPERTS for _ in range(r.LAYERS)]
        self.keep = [set() for _ in range(r.LAYERS)]
        self.misses = bytearray()
        self.fills = self.peak = 0

    def request(self, layer, rows, prefix=False):
        # The pinned 448/206-token roots fit one group per layer. Concatenate
        # all four suffixes in input order before splitting into 64-row updates.
        require(0<len(rows)<=r.CHUNK*(8 if prefix else 4),'group width')
        score = self.scores[layer]
        demand = set()
        for start in range(0,len(rows),r.CHUNK):
            block = rows[start:start+r.CHUNK]
            scale = self.decay**len(block)
            score = [x*scale for x in score]
            for t,row in enumerate(block):
                weight = self.decay**(len(block)-t-1)
                for k in row:
                    score[k] += weight
                    demand.add(k)
        self.scores[layer] = score
        before = self.keep[layer]
        missing = sorted(demand-before)
        self.misses.extend(struct.pack(f'<{len(missing)}I',*(layer*r.EXPERTS+k for k in missing)))
        self.fills += len(missing)
        slots = nested.SLOTS-r.EXPERTS if prefix else nested.SLOTS
        cap = r.quota(slots,layer)
        self.keep[layer] = set(sorted(before|demand,key=lambda k:(-score[k],k))[:cap])
        self.peak = max(self.peak,sum(map(len,self.keep)))
        require(self.peak<=nested.SLOTS,'resident bound')

    def prompt(self, raw, n, grouped=False, prefix=False):
        # The root and the four short suffixes are both layer-major on disk.
        # Ordinary appends are chunk-major with a separate trim per chunk.
        if grouped:
            events = iter(r.events(raw,n,'prefix'))
            for layer in range(r.LAYERS):
                rows = []
                for _ in range(0,n,r.CHUNK):
                    event = next(events)
                    require(event.layer==layer,'group order')
                    rows.extend(event.rows)
                self.request(layer,rows,prefix)
            require(next(events,None) is None,'group end')
        else:
            for event in r.events(raw,n,'suffix'):
                self.request(event.layer,event.rows)


def replay(head,records,ranks,grouped):
    """Check all expert-byte deltas and hash little-endian fill IDs in submission order."""
    n = head['prefix']
    require(head['slots']==nested.SLOTS and 0<n<=512 and head['cap']==64 and
            head['mode'] in (0,1) and head['console_qualified'] is False,'head')
    cache = Cache()
    offset = 0
    records = iter(records)

    def prefill(length,expected,joint=False,prefix=False):
        nonlocal offset
        start = cache.fills
        end = offset+length*r.STEP
        cache.prompt(ranks[offset:end],length,joint,prefix)
        offset = end
        count = cache.fills-start
        require(type(expected) is int and count*r.SLOT==expected,'prefill expert bytes')
        return count

    root = prefill(n,head['prefix_expert_bytes'],True,True)
    groups = []
    for start in range(0,12,4):
        before = cache.fills
        group = dict(start=start,project=0,suffixes=[],decode=[])
        if grouped:
            project,wave = next(records),next(records)
            cut = project['cut']
            require(project['start']==wave['start']==start and wave['count']==4 and
                    0<cut-n<=128,'project order')
            group['project'] = prefill(cut-n,project['project']['expert_bytes'])
        jobs = [next(records) for _ in range(4)]
        if grouped:
            widths = [j['prompt']-cut for j in jobs]
            require(all(1<=x<=64 for x in widths),'short suffixes')
            group['suffixes'].append(prefill(sum(widths),wave['suffixes']['expert_bytes'],True))
        for i,j in enumerate(jobs,start):
            require(j['job']==i and 1<=j['output']<=64 and
                    j['positions']==j['prompt']+j['output']-1,'job identity')
            if not grouped:
                group['suffixes'].append(prefill(j['prompt']-n,j['prefill']['expert_bytes']))
            # feedback validates every rank permutation and checks exact
            # accepted rows on rewind, while retaining all executed events.
            offset,events,accepted,rejected,executed = r.feedback(
                ranks,offset,j['blocks'],j['output']-1,head['mode'])
            require(rejected==j['rejections'] and len(accepted)//r.STEP==
                    j['proposed_matches']+len(j['blocks']),'verification counters')
            cursor = iter(events)
            mark = cache.fills
            replay_fills = 0
            for width,advance,rewind in j['blocks']:
                for count,again in ((width,False),(rewind,True)):
                    if not count:
                        continue
                    begin = cache.fills
                    for layer in range(r.LAYERS):
                        event = next(cursor)
                        require(event.layer==layer and len(event.rows)==count,'feedback order')
                        cache.request(layer,event.rows)
                    if again:
                        replay_fills += cache.fills-begin
            used = cache.fills-mark
            require(next(cursor,None) is None and type(j['decode']['expert_bytes']) is int
                    and j['decode']['expert_bytes']==used*r.SLOT,'decode expert bytes')
            group['decode'].append(dict(fills=used,replay_fills=replay_fills,executed=executed,
                discarded=sum(width-advance for width,advance,_ in j['blocks']),
                replayed=sum(again for _,_,again in j['blocks'])))
        group.update(fills=cache.fills-before,
                     u32_misses_sha256=sha256(cache.misses[4*before:]).hexdigest())
        groups.append(group)
    order = sha256(cache.misses).hexdigest()
    if grouped:
        require(next(records)=={'misses_sha256':order},'nested ordered misses')
    require(next(records,None) is None and offset==len(ranks),'trailing trace')
    return dict(prefix_fills=root,groups=groups,fills=cache.fills,peak_slots=cache.peak,
                u32_misses_sha256=order,native_order_checked=grouped)


def read_job(path,original,ref,ids,n,fmt,arm,part,grouped):
    mode = int(fmt=='native')
    doc = summary.load(path.with_suffix('.json'))
    # Rebuild the published receipt with the existing equivalence checker,
    # including the original prototype's accepted rank and logit identities.
    if grouped:
        rebuilt = nested.inspect(path,ref,ids,n,mode,original)
    else:
        rebuilt = v.read_run(path,ref['jobs'],n,mode,nested.SLOTS,True)
        require(nested.prefix_digest(path,n)==ref['prefix_rank_sha256'],'serial prefix')
        for row,digest in zip(rebuilt['jobs'],nested.prior_ranks(original,ref,n),strict=True):
            row['canonical_sha256'] = digest
    rebuilt.update(binary=nested.PIN if grouped else v.JOINT,format=fmt,nested=grouped,
                   arm=arm,part=part,source_sha256=nested.sha(original.with_suffix('.json')),
                   totals=nested.totals(rebuilt,grouped))
    require(panel.digest(doc)==panel.digest(rebuilt),path.stem)
    raw = path.read_bytes()
    ranks = path.with_suffix('.ranks').read_bytes()
    require(sha256(raw).hexdigest()==doc['trial_sha256'] and
            sha256(ranks).hexdigest()==doc['raw_ranks_sha256'],path.stem)
    head,*records = map(json.loads,raw.splitlines())
    for item in [head,*records]:
        for phase in [item]+[v for v in item.values() if isinstance(v,dict)]:
            for key,x in phase.items():
                if key=='ms' or key.endswith('_ms'):
                    require(math.isfinite(x) and x>=0,'phase time')
                if key=='page_bytes':
                    require(type(x) is int and x>=0 and x%4096==0,'page accounting')
    result = replay(head,records,ranks,grouped)
    require(result['fills']==doc['totals']['fills'],'total fills')
    result.update(receipt_sha256=nested.sha(path.with_suffix('.json')))
    return result


def report(root,source,arm):
    lock = summary.load(root/'dev-lock.json')
    require(panel.digest(lock)==summary.LOCKS['dev'],'development commitment')
    batches = []
    for fmt in ('native','compact'):
        ids,n,_ = compact.inputs(panel,source,fmt,arm)
        spec = lock['inputs'][f'{fmt}-{arm}']
        hashes = [v.e.digest(nested.split_host.packed(q)) for q in ids]
        require(panel.digest(hashes)==spec['ordered_sha256'] and n==spec['prefix'],'rendered inputs')
        for part in (0,1):
            section = slice(part*12,part*12+12)
            base = 'panel' if fmt=='native' else 'dev-compact'
            original = root/f'{base}-{arm}-{part}.jsonl'
            ref = summary.load(original.with_suffix('.json'))
            require(ref['plan']==(nested.PLAN if fmt=='native' else nested.COMPACT) and
                    ref['arm']==arm and ref['part']==part and ref['binary']==lock['binary'] and
                    [j['prompt_sha256'] for j in ref['jobs']]==hashes[section] and
                    [j['case'] for j in ref['jobs']]==[j.key for j in panel.CASES[section]],'control')
            pair = dict(format=fmt,part=part)
            for schedule in ('serial','nested'):
                path = root/f'projects-{fmt}-{arm}-{part}-{schedule}.jsonl'
                pair[schedule] = read_job(path,original,ref,ids[section],n,fmt,arm,part,schedule=='nested')
            require(pair['nested']['prefix_fills']==pair['serial']['prefix_fills'],'same root')
            batches.append(pair)
    return dict(arm=arm,slots=nested.SLOTS,slot_bytes=r.SLOT,pairs=batches,
                scope='Offline Strix rank replay. All expert-byte counters. Native order digest only for nested.',
                console_qualified=False)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path('.'))
    parser.add_argument('--source',type=Path,default=Path('../source'))
    parser.add_argument('--arm',choices=panel.ARMS,default='reference')
    args = parser.parse_args()
    print(json.dumps(report(args.root,args.source,args.arm),indent=2,sort_keys=True))
