# SPDX-License-Identifier: GPL-3.0-only
"""Cold expert file-page LRU under one shared application and file memory allowance."""
import argparse
from collections import OrderedDict
from hashlib import sha256
import json
from pathlib import Path

from engines.loyal.page_lab.replay import PAGE, pages
from . import growth as g

PIN = 'a32b1d3614fc7ab33f9e0225682f3ba4da31f0fc61036817cc205f541e259a3b'
ARMS = ('fixed', 'retain_64_mib', 'full')
SHARES = (0, 25, 50, 75, 100)


def require(ok):
    if not ok:
        raise ValueError('inconsistent shared page budget replay')


def charged(slots):
    """Charge both anonymous allocations separately at whole-page granularity."""
    require(type(slots) is int and 0 <= slots <= 4096)
    return ((slots*g.SLOT+PAGE-1)//PAGE)*PAGE


def capacity(reserve, start, extra, percent):
    require(type(reserve) is int and type(percent) is int and 0 <= percent <= 100)
    margin = g.AVAILABLE-reserve-charged(start)-charged(extra)
    require(reserve >= g.BASE and margin >= 0 and start+extra <= 4096)
    return (margin//PAGE)*percent//100


def span(key):
    require(type(key) is int and 0 <= key < g.EXPERTS*g.LAYERS)
    return range(key*g.SLOT//PAGE, ((key+1)*g.SLOT+PAGE-1)//PAGE)


def distinct(keys):
    """Unbounded cold control. Adjacent spans can overlap by one page."""
    count = end = 0
    for key in sorted(set(keys)):
        region = span(key)
        count += region.stop-max(end,region.start)
        end = region.stop
    return count


def prompt_order(ids):
    """One full layer sweep, at most eight chunks per group, sorted new IDs per group."""
    misses = []
    for layer in range(g.LAYERS):
        seen = set()
        for start in range(0,len(ids),8*g.CHUNK):
            keys = set(ids[start:start+8*g.CHUNK,layer,:].tobytes())
            misses.extend(layer*g.EXPERTS+x for x in sorted(keys-seen))
            seen.update(keys)
    return misses


def feedback_order(initial, tail, arm):
    """Return all layer batches, including hits-only batches and step boundaries."""
    resident = OrderedDict.fromkeys(initial)
    digest = sha256()
    out = []
    for row, expected in zip(tail,arm['by_step'],strict=True):
        step = []
        for layer, experts in enumerate(row):
            absent = []
            for expert in sorted(experts.tobytes()):
                key = layer*g.EXPERTS+expert
                if key in resident:
                    resident.move_to_end(key)
                else:
                    absent.append(key)
            for key in absent:
                if len(resident) == arm['decode_slots']:
                    resident.popitem(last=False)
                resident[key] = None
            step.append(absent)
            digest.update(g.pack(absent))
        require(sum(map(len,step)) == expected)
        out.append(step)
    require(len(resident) == arm['final_resident'] and digest.hexdigest()==arm['decode_misses_sha256'])
    return out


class FileLRU:
    """Ascending demand pages only. Finish one record before the next, in issue order."""
    def __init__(self, last, keep):
        # The prefill remainder is strictly less than a slot for these three fixtures.
        # The entire surviving page stack is a suffix of the final prefill read.
        touched = span(last)
        require(type(keep) is int and 0 <= keep <= len(touched))
        self.pages = OrderedDict.fromkeys(touched[len(touched)-keep:])
        self.limit = keep
        self.touched = self.missing = self.requests = self.cached = self.edge = 0

    def resize(self, limit):
        require(type(limit) is int and limit >= 0)
        self.limit = limit
        while len(self.pages) > limit:
            self.pages.popitem(last=False)

    def visit(self, key):
        region = span(key)
        cache = self.pages
        self.touched += len(region)
        run = count = 0
        for page in region:
            if page in cache:
                cache.move_to_end(page)
                self.edge += (page*PAGE < key*g.SLOT or (page+1)*PAGE > (key+1)*g.SLOT)
                run = 0
            else:
                if not run:
                    self.requests += 1
                run += 1
                count += 1
                if self.limit:
                    cache[page] = None
                    if len(cache) > self.limit:
                        cache.popitem(last=False)
        self.cached += count == 0
        self.missing += count


def simulate(last, trace, batches, slots, share, *, lazy=False):
    """Charge the full growth slab or, as a sensitivity check, pages through the last put."""
    start = trace['prefill_slots']
    resident = trace['resident']
    require(0 <= resident <= start <= slots)
    retained = capacity(trace['reserve'],start,0,share)
    lru = FileLRU(last,retained)
    opening = capacity(g.BASE,start,0 if lazy else slots-start,share)
    lru.resize(opening)
    checkpoints = {}
    for step, groups in enumerate(batches,1):
        for group in groups:
            # One feedback layer routes eight distinct IDs. All misses have
            # finished their reads before the first is inserted into ExpertCache.
            require(len(group) <= g.TOP_K)
            for key in group:
                lru.visit(key)
            resident = min(slots,resident+len(group))
            if lazy:
                lru.resize(capacity(g.BASE,start,max(0,resident-start),share))
        if step in (8,16,32,len(batches)):
            checkpoints[str(step)] = lru.missing
    require(lru.requests <= lru.missing <= lru.touched)
    return dict(percent=share, carried_pages=retained, first_capacity=opening,
                final_capacity=lru.limit, feedback_pages=lru.touched,
                feedback_hits=lru.touched-lru.missing, shared_edge_hits=lru.edge,
                cached_records=lru.cached, spans_4k=lru.missing, spans_1m=lru.requests,
                missed_bytes=lru.missing*PAGE, cumulative_misses=checkpoints)


def analyze(folder, trace):
    n = trace['prompt']
    ids, _, digest = g.read_trace(folder,trace)
    start,target = g.limits(n)
    require(n in g.LENGTHS and digest==trace['input_sha256'] and start==trace['prefill_slots']
            and trace['reserve']==g.reserve(n) and target==trace['results']['full']['decode_slots'])
    initial, head = g.prefill(ids[:n],start,8)
    require(all(trace[k]==v for k,v in head.items()))
    prompt = prompt_order(ids[:n])
    require(len(prompt)==head['prefill_fills'] and
            sha256(g.pack(prompt)).hexdigest()==head['prefill_misses_sha256'])
    budgets = [capacity(trace['reserve'],start,0,p) for p in SHARES]
    require(budgets[-1]*PAGE < g.SLOT)
    prefill = pages(prompt,budgets)
    unique = set()
    for layer in range(g.LAYERS):
        unique.update(layer*g.EXPERTS+k for k in set(ids[:,layer,:].tobytes()))
    require(prefill[-1]['unique_pages']==distinct(prompt))
    for p,r in zip(SHARES,prefill,strict=True):
        r.update(percent=p)
    report = dict(prompt=n, feedback=len(ids)-n, prefill_slots=start, reserve=trace['reserve'],
                  prefill_fills=len(prompt), prefill_misses_sha256=head['prefill_misses_sha256'],
                  raw_ranks_sha256=trace['raw_ranks_sha256'], prefill=prefill,
                  unbounded=dict(records=len(unique), pages=distinct(unique)), arms={})
    for name in ARMS:
        arm = trace['results'][name]
        slots = arm['decode_slots']
        groups = feedback_order(initial, ids[n:], arm)
        require(set(prompt).union(*(group for step in groups for group in step))==unique)
        require(sum(arm['by_step'])==arm['decode_fills'])
        entry = dict(decode_slots=slots, decode_fills=arm['decode_fills'],
                     decode_misses_sha256=arm['decode_misses_sha256'],
                     app_slots_bytes=charged(start)+charged(slots-start))
        for mode in ('reserved','first_touch'):
            rows = []
            for p,first in zip(SHARES,prefill,strict=True):
                value = simulate(prompt[-1],trace,groups,slots,p,lazy=mode=='first_touch')
                require(value['carried_pages']==first['cache_pages'] and
                        value['final_capacity']==capacity(g.BASE,start,slots-start,p))
                value.update(total_missed_bytes=value['missed_bytes']+first['missed_bytes'])
                rows.append(value)
            entry[mode] = rows
        require(slots>start or entry['reserved']==entry['first_touch'])
        report['arms'][name] = entry
    return report


def study(folder):
    raw = (g.ARCHIVE/'residency/growth.json').read_bytes()
    require(sha256(raw).hexdigest()==PIN)
    ref = json.loads(raw)
    require(ref['console_qualified'] is False and ref['available']==g.AVAILABLE and
            ref['base']==g.BASE and ref['slot_bytes']==g.SLOT and
            tuple(r['prompt'] for r in ref['traces'])==g.LENGTHS)
    return dict(scope='Expert bank only. Serialized 4 KiB page LRU. No timing, RPC or device result.',
                console_qualified=False, growth_sha256=PIN, available=g.AVAILABLE,
                base=g.BASE, slot_bytes=g.SLOT, page_bytes=PAGE, shares=list(SHARES),
                traces=[analyze(folder,row) for row in ref['traces']])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stripe',type=Path)
    args = parser.parse_args()
    print(json.dumps(study(args.stripe), indent=2, allow_nan=False))
