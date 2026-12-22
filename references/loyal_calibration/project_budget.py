# SPDX-License-Identifier: GPL-3.0-only
"""Hold executed router traces fixed and spend each schedule's own remaining expert budget."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct

from engines.loyal.residency import replay as r
from . import nested, panel, project_replay, summary
from .summary import require

MIB = 1 << 20
AVAILABLE = 5632*MIB
BASE = 3440*MIB
SCHEDULES = ('serial','nested')


def budget(prefix, grouped):
    """Match verify.cpp's conservative concurrent reserves. Never pool separate batches."""
    require(prefix in (448,206) and type(grouped) is bool,'project geometry')
    chunks = (prefix+63)//64
    width = max(4 if grouped else 1,min(chunks,8))
    extra = (2*chunks+4+68+84+12*width+8+(228+68 if grouped else 0))*MIB
    room = AVAILABLE-BASE-extra
    maximum = min(4096,room//r.SLOT)
    require(maximum>=nested.SLOTS and 0<=room-maximum*r.SLOT<r.SLOT,'maximum feasible')
    return dict(extra_bytes=extra,expert_budget_bytes=room,maximum_slots=maximum,
                matched_unspent_bytes=room-nested.SLOTS*r.SLOT,
                maximum_unspent_bytes=room-maximum*r.SLOT)


def requests(head,records,ranks):
    """One event per real lookup. A joint projection trims once after all its chunks."""
    offset = 0
    prefix = head['prefix']

    def prompt(phase,n,joint):
        nonlocal offset
        end = offset+n*r.STEP
        rows = iter(r.events(ranks[offset:end],n,'prefix' if joint else 'suffix'))
        offset = end
        if joint:
            for layer in range(r.LAYERS):
                parts = [next(rows) for _ in range(0,n,r.CHUNK)]
                require(all(ev.layer==layer for ev in parts),phase)
                yield phase,layer,tuple(row for ev in parts for row in ev.rows)
            require(next(rows,None) is None,'group end')
        else:
            for ev in rows:
                yield phase,ev.layer,ev.rows

    yield from prompt('prefix',prefix,True)
    cut = prefix
    for i,rec in enumerate(records):
        if 'project' in rec:
            cut = rec['cut']
            yield from prompt('project',cut-prefix,False)
        elif 'suffixes' in rec:
            group = records[i+1:i+5]
            require(len(group)==4 and all(0<j['prompt']-cut<=64 for j in group),'suffixes')
            yield from prompt('suffix',sum(j['prompt']-cut for j in group),True)
        elif 'job' in rec:
            if 'prefill' in rec:
                yield from prompt('suffix',rec['prompt']-prefix,False)
            # Even discarded input rows affect cache state. Replay updates
            # that same cache again, without any rewind of admission scores.
            offset,events,_,_,_ = r.feedback(ranks,offset,rec['blocks'],rec['output']-1,head['mode'])
            for ev in events:
                yield 'feedback',ev.layer,ev.rows
        else:
            require(set(rec)=={'misses_sha256'},'unknown phase')
    require(offset==len(ranks),'rank length')


def simulate(events,slots):
    """Vary half-life and layer quotas together. Never use labels or future token ranks."""
    require(type(slots) is int and 512<=slots<=4096,'slot range')
    half = min(32.,max(4.,1.5*slots/320.))
    decay = .5**(1/half)
    weights = [decay**j for j in range(r.CHUNK+1)]
    scores = [[0.]*r.EXPERTS for _ in range(r.LAYERS)]
    keep = [set() for _ in range(r.LAYERS)]
    fills = dict(prefix=0,project=0,suffix=0,feedback=0)
    digest = sha256()
    resident = peak = 0
    for phase,layer,rows in events:
        prior = keep[layer]
        values = scores[layer]
        demand = set()
        for start in range(0,len(rows),r.CHUNK):
            chunk = rows[start:start+r.CHUNK]
            values = [x*weights[len(chunk)] for x in values]
            for t,row in enumerate(chunk):
                w = weights[len(chunk)-1-t]
                demand.update(row)
                for key in row:
                    values[key] += w
        scores[layer] = values
        misses = sorted(demand-prior)
        fills[phase] += len(misses)
        digest.update(struct.pack(f'<{len(misses)}I',*(layer*r.EXPERTS+k for k in misses)))
        cap = r.quota(slots-r.EXPERTS if phase=='prefix' else slots,layer)
        selected = sorted(demand|prior,key=lambda k:(-values[k],k))[:cap]
        resident += len(selected)-len(prior)
        peak = max(peak,resident)
        require(0<=resident<=slots,'occupancy')
        keep[layer] = set(selected)
    count = sum(fills.values())
    return dict(slots=slots,half_life=half,peak_slots=peak,phase_fills=fills,fills=count,
                expert_bytes=count*r.SLOT,u32_misses_sha256=digest.hexdigest())


def study(path,control,grouped):
    raw = path.with_suffix('.jsonl').read_bytes()
    ranks = path.with_suffix('.ranks').read_bytes()
    doc = summary.load(path)
    require(nested.sha(path)==control['receipt_sha256'] and
            sha256(raw).hexdigest()==doc['trial_sha256'] and
            sha256(ranks).hexdigest()==doc['raw_ranks_sha256'],path.name)
    head,*records = map(json.loads,raw.splitlines())
    memory = budget(head['prefix'],grouped)
    require(memory['extra_bytes']==head['extra'] and head['slots']==nested.SLOTS,'reserve')
    events = list(requests(head,records,ranks))
    matched = simulate(events,nested.SLOTS)
    require(all(matched[k]==control[k] for k in ('u32_misses_sha256','fills','peak_slots')) and
            matched['phase_fills']['prefix']==control['prefix_fills'],'matched control')
    maximum = simulate(events,memory['maximum_slots'])
    require(maximum['phase_fills']['prefix']==control['prefix_fills'],'cold prefix')
    return dict(receipt_sha256=control['receipt_sha256'],memory=memory,matched=matched,maximum=maximum)


def totals(pairs):
    result = {}
    for fmt in ('native','compact'):
        items = [p for p in pairs if p['format']==fmt]
        require(sorted(x['part'] for x in items)==[0,1],fmt)
        result[fmt] = {}
        for case in ('matched','maximum'):
            totals = {}
            for schedule in SCHEDULES:
                a,b = (item[schedule][case] for item in items)
                require(a['slots']==b['slots'],'paired capacity')
                count = a['fills']+b['fills']
                totals[schedule] = dict(slots=a['slots'],fills=count,expert_bytes=count*r.SLOT)
            saved = totals['serial']['fills']-totals['nested']['fills']
            result[fmt][case] = dict(**totals,saved_fills=saved,saved_bytes=saved*r.SLOT)
    return result


def report(root,source,arm):
    # Revalidate the actual control runs and the full ordered miss digest
    # where emitted. The simulation uses only rank and schedule geometry.
    anchor = project_replay.report(root,source,arm)
    pairs = []
    for prior in anchor['pairs']:
        fmt,part = prior['format'],prior['part']
        item = dict(format=fmt,part=part)
        for schedule in SCHEDULES:
            path = root/f'projects-{fmt}-{arm}-{part}-{schedule}.json'
            item[schedule] = study(path,prior[schedule],schedule=='nested')
        pairs.append(item)
    return dict(scope='Fixed Strix router traces. Maximum slot counts modeled only. No timing or physical I/O.',
                arm=arm,console_qualified=False,available_bytes=AVAILABLE,base_bytes=BASE,
                slot_bytes=r.SLOT,totals=totals(pairs),pairs=pairs)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path('.'))
    parser.add_argument('--source',type=Path,default=Path('../source'))
    parser.add_argument('--arm',choices=panel.ARMS,default='reference')
    args = parser.parse_args()
    print(json.dumps(report(args.root,args.source,args.arm),indent=2,sort_keys=True))
