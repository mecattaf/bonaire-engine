# SPDX-License-Identifier: GPL-3.0-only
"""Conditional unicast demand for complete jobs on a shared NAS port. No inference."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from engines.loyal.page_lab import replay as p
from engines.loyal.residency import replay as r
from references.loyal_memory import effort, fit_data

PORT = 1000  # assumed downstream megabits/s, decimal
RATES = (100,250,500,1000)
CACHE = 32*p.MIB
PINS = {
    'morning/wave-low-1.json':'1babf85f292acc4e75a90c7a5d9ed1152375c38dc2ad81290d16866f4a944117',
    'morning/wave-off-1.json':'72f274250af0c39593bf09312a0f39b86332eeecfd62caa05c2fa522aa32f31c',
    'morning/wave-specialist-1.json':'0a0067829d77f1b89a032ebbcb3936c01ba57f5c3e9b0c540dd9c4d66cf88b7e',
    'page_lab/replay.json':'2c3b5e04228c33d6d21fc6a40b1a69e72aeab53a34501c4e1af442849d4a608a',
}


def check(condition):
    if not condition:
        raise ValueError('inconsistent uplink comparison')


def pin(path):
    raw = (p.seek.EVIDENCE/path).read_bytes()
    check(sha256(raw).hexdigest()==PINS[path])
    return json.loads(raw)


def shared_cost(loads, rate):
    """Return exact client-byte equivalents times PORT, with equal shares until each exit."""
    check(1<=len(loads)<=4 and all(type(n) is int and n>0 for n in loads))
    check(type(rate) is int and 0<rate<=PORT)
    prior = total = 0
    for i,done in enumerate(sorted(loads)):
        active = len(loads)-i
        total += (done-prior)*max(PORT,active*rate)
        prior = done
    return total


def sensitivity(loads, baseline):
    """Ratios to one grouped worker serving the identical jobs at the same client cap."""
    check(type(baseline) is int and baseline>0)
    cost = baseline*PORT
    first = next((rate for rate in range(1,PORT+1) if shared_cost(loads,rate)>=cost),None)
    return dict(total=sum(loads), peak=max(loads), independent_ratio=round(max(loads)/baseline,6),
                shared_ratios=[round(shared_cost(loads,rate)/cost,6) for rate in RATES],
                first_nonwinning_mbps=first)


def sources(name):
    """Match serial tag verification against the four-suffix native receipt and prediction."""
    panel = name.removesuffix('-1')
    wave = pin('morning/wave-'+name+'.json')
    serial, = [d for d in p.pin('morning/release.json')['reports']
               if d['panel']==panel and d['mode']==1]
    expected, = [d['four_suffixes'] for d in p.pin('seek_lab/replay.json')['panels'] if d['name']==name]
    page, = [d for d in pin('page_lab/replay.json')['panels'] if d['name']==name]
    check(wave['misses_sha256']==expected['u32_misses_sha256']==
          page['grouped']['reference']['u32_misses_sha256'])
    for doc in (wave,serial):
        check(doc['panel']==panel and doc['mode']==1 and doc['slots']==r.SLOTS and
              doc['console_qualified'] is False and doc['prefix']==r.PREFIX and doc['cap']==64 and
              doc['prefix_expert_bytes']==expected['prefix']*r.SLOT and
              doc['prefix_ranks_sha256']==wave['prefix_ranks_sha256'])
    for group,cohort in zip(wave['groups'],expected['cohorts'],strict=True):
        check(group['start']==cohort['first'] and group['count']==4 and
              group['suffixes']['expert_bytes']==cohort['suffix']*r.SLOT)
        start = group['start']
        check([q['decode']['expert_bytes'] for q in wave['jobs'][start:start+4]]==
              [k*r.SLOT for k in cohort['feedback']])
    cases = fit_data.cases('test') if panel=='specialist' else effort.CASES
    for i,(job,base,case) in enumerate(zip(wave['jobs'],serial['jobs'],cases,strict=True)):
        check(job['job']==i and job['case']==case.key and job['stop'] is True and
              all(job[k]==base[k] for k in ('job','case','prompt','output','stop','positions',
                  'executed','scores_sha256','ranks_sha256','prompt_sha256')))
    return serial,wave,page,cases


def lane(data,start,size,grouped):
    """Reindex only assigned jobs. Recompute every miss from an empty private cache."""
    sub = {'prefix':data['prefix']}
    for i in range(size):
        for part in ('suffix','feedback'):
            sub[f'{i}.{part}'] = data[f'{i+start}.{part}']
    ids,phases,identity = p.sequence(sub,grouped,r.SLOTS)
    cold,lru = p.pages(ids,[0,CACHE//p.PAGE])
    check(p.fixed_bytes(grouped)+CACHE+r.SLOTS*r.SLOT<=p.seek.FIXTURE)
    return dict(start=start, jobs=size, prefix=phases['prefix']*r.SLOT,
                logical=len(ids)*r.SLOT, page_cold=cold['missed_bytes'],
                page_lru=lru['missed_bytes'], compulsory=lru['unique_pages']*p.PAGE,
                order_sha256=identity['u32_misses_sha256'])


def designs(n):
    """Assign contiguous blocks before looking at demand, grade or answer length."""
    check(n in (4,12,16))
    yield 'serial',False,1
    yield 'wave',True,1
    if n==16:
        yield 'two_waves',True,2
    if n>4:
        yield 'one_wave_each',True,n//4
    yield 'four_serial',False,4


def model(lanes, baseline):
    return {key:sensitivity([w[key] for w in lanes],baseline[key])
            for key in ('logical','page_lru')}


def bands(routes,profile):
    """Retrospective minimum among tested partitions only. Break ties with fewer workers."""
    loads = {label:[w[profile] for w in route['lanes']] for label,route in routes.items()}
    changes = []
    for rate in range(1,PORT+1):
        _,_,winner = min((shared_cost(sizes,rate),len(sizes),label)
                         for label,sizes in loads.items())
        if not changes or changes[-1]['route']!=winner:
            changes.append(dict(from_mbps=rate,route=winner))
    return changes


def study(root,name):
    serial,wave,pages,cases = sources(name)
    data,_,binding = r.load(root,name)
    check(binding['raw_ranks_sha256']==pages['raw_ranks_sha256'])
    cached = {}
    def replay(n):
        routes = {}
        for label,grouped,count in designs(n):
            lanes = []
            for start in range(0,n,n//count):
                key = (start,n//count,grouped)
                if key not in cached:
                    cached[key] = lane(data,*key)
                lanes.append(cached[key])
            routes[label] = dict(lanes=lanes,grouped=grouped)
        baseline = routes['wave']['lanes'][0]
        for label,route in routes.items():
            route['model'] = model(route['lanes'],baseline)
        jobs = serial['jobs'][:n]
        correct = [j['grade']=='pass' for j in jobs]
        return dict(jobs=n, predictions=sum(j['output'] for j in jobs), exact=sum(correct),
                    correct_declines=sum(ok and not c.tool for ok,c in zip(correct,cases[:n],strict=True)),
                    rendered=sum(j['prompt'] for j in jobs),
                    executed_feedback=sum(j['executed'] for j in jobs), routes=routes,
                    minima={k:bands(routes,k) for k in ('logical','page_lru')})
    result = dict(name=name, accepted_chain_sha256=binding['accepted_chain_sha256'],
                  first_four=replay(4), full=replay(len(cases)))
    for key,n in [('first_four',4),('full',len(cases))]:
        for label,doc in [('serial',serial),('wave',wave)]:
            extra = (sum(g['suffixes']['expert_bytes'] for g in wave['groups'][:n//4]) if label=='wave'
                     else sum(j['prefill']['expert_bytes'] for j in serial['jobs'][:n]))
            total = doc['prefix_expert_bytes']+extra+sum(j['decode']['expert_bytes'] for j in doc['jobs'][:n])
            item = result[key]['routes'][label]['lanes'][0]
            check(item['logical']==total)
            if key=='full':
                ref = pages['grouped' if label=='wave' else 'release']
                check(item['order_sha256']==ref['reference']['u32_misses_sha256'] and
                      item['page_cold']==ref['fixed_slots'][0]['missed_bytes'] and
                      item['compulsory']==ref['fixed_slots'][0]['unique_pages']*p.PAGE)
    return result


def report(root):
    return dict(scope='Conditional equal-share byte ratios on Strix trace replays. No network measurements.',
                console_qualified=False, inputs={**p.PINS,**PINS}, raw_receipts={k:r.RECEIPTS[k] for k in p.NAMES},
                slots=r.SLOTS,slot_bytes=r.SLOT,client_page_cache=CACHE,shared_prefix=r.PREFIX,
                port_mbps=PORT, rates_mbps=RATES, panels=[study(root,name) for name in p.NAMES])


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('morning',type=Path)
    print(json.dumps(report(parser.parse_args().morning),indent=2,sort_keys=True,allow_nan=False))
