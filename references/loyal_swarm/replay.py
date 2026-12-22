# SPDX-License-Identifier: GPL-3.0-only
"""Replay archived Pups predictions. Separate whole jobs from same-job voting."""
import argparse
from collections import Counter
from itertools import combinations, product
import json
from pathlib import Path
import re

from .receipts import Archive, BRANCH, INVENTORY, REVISION, SLOT, procedure, require, tools


def cost(jobs, batches=()):
    """Charge each complete warm batch once. Any other attempts are fresh processes."""
    groups = list(batches)
    prompt = sum(j.run['prompt'] for j in jobs)
    outputs = sum(j.output for j in jobs)
    reads = sum(j.run['expert_bytes'] for j in jobs)
    calls = len(jobs)
    for batch in groups:
        rows, prefix = batch['queries'], batch['prefix']
        calls += len(rows)
        prompt += sum(q['positions']-prefix for q in rows) + prefix
        outputs += sum(len(q['ids']) if 'ids' in q else q['output'] for q in rows)
        reads += batch['expert_bytes']
    # The final prompt position gives the first prediction. No feedback of the stop ID.
    return dict(processes=len(jobs)+len(groups),calls=calls,prompt=prompt,output=outputs,
                evaluated=prompt+outputs-calls,expert_bytes=reads)


def exact(jobs):
    correct = [j for j in jobs if j.grade=='pass']
    return dict(jobs=len(jobs),correct=len(correct),correct_declines=sum(j.decline for j in correct),
                failures={j.name:j.grade for j in jobs if j.grade!='pass'})


def placements(weights):
    """Exhaustive hindsight accounting for four indivisible batches, no timing model."""
    require(len(weights)==4)
    result = []
    for workers in range(1,5):
        def place(mapping):
            lanes = [[k for k,w in zip(weights,mapping,strict=True) if w==i] for i in range(workers)]
            return max(sum(weights[k] for k in keys) for keys in lanes), lanes
        peak,lanes = min(place(m) for m in product(range(workers),repeat=4) if len(set(m))==workers)
        result.append(dict(workers=workers,lanes=lanes,peak_expert_bytes=peak))
    return result


def four_queues(archive, inventory, effort):
    names = ('api-procedure','directory','inventory-'+inventory,'dsh-'+effort)
    cold = [j for k in names for j in archive.jobs[k]]
    require(len(cold)==48 and len({j.run['prompt_sha256'] for j in cold})==48)
    grouped = {k:archive.warm[k] for k in names}
    whole = cost([],grouped.values())
    prefix_ids = sum(b['prefix'] for b in grouped.values())
    prefix_bytes = sum(b['prefix_expert_bytes'] for b in grouped.values())
    def floor(n):
        # Only the initial contiguous run on worker zero has a known suffix
        # cost. Set every later fill count to zero, even for long answers.
        return 4*prefix_bytes+sum(q['prompt_bytes']+q['decode_bytes']
                                  for b in grouped.values() for q in b['queries'][:n])
    split = dict(processes=16,prompt=whole['prompt']+3*prefix_ids,
                 prefix_bytes_alone=4*prefix_bytes,
                 round_robin_floor=floor(1),contiguous_floor=floor(3))
    control = [k for k in names if k in archive.zero]
    return dict(queues=names,**exact_namespaced(archive,names),fresh=cost(cold),whole=whole,
                placement=placements({k:v['expert_bytes'] for k,v in grouped.items()}),
                split=split,matched=dict(queues=control,no_rewind=cost([],[archive.zero[k] for k in control]),
                                         reuse=cost([],[archive.warm[k] for k in control])))


def exact_namespaced(archive, names):
    groups = [exact(archive.jobs[k]) for k in names]
    return {key:sum(g[key] for g in groups) for key in ('jobs','correct','correct_declines')}


# A valid NO_CALL must not collapse to the same value as a malformed output.
DECLINE = ('NO_CALL',)


def canonical(arm,text):
    """Normalize proposal syntax without seeing the question, grade or expected values."""
    text = text.strip(' \t\r\n')
    if not text.isascii() or len(text)>640:
        return None
    if arm.startswith('api-'):
        m = procedure.CALL.fullmatch(text)
        if not m or len(text)>320:
            return None
        return (m[1],*(arg.strip() for arg in m[2].split(',')))
    if text=='NO_CALL':
        return DECLINE
    if arm.endswith('-schema'):
        m = re.fullmatch(r'<tool_call>\n<function=([a-z_]+)>\n(.+)\n</function>\n</tool_call>',text,re.S)
        if not m or m[1] not in tools.SCHEMAS:
            return None
        name = m[1]
        args = re.findall(r'<parameter=([a-z_]+)>\n([A-Z0-9]+)\n</parameter>',m[2])
        if tools.answer(name,args)!=text or len(dict(args))!=len(args):
            return None
        values = dict(args)
    else:
        name,*rest = text.split(' ')
        if name not in tools.SCHEMAS:
            return None
        fields = tools.SCHEMAS[name][1]
        if len(rest)!=len(fields) or len(text)>80:
            return None
        values = dict(zip(fields,rest,strict=True))
    fields = tools.SCHEMAS[name][1]
    if values.keys()!=fields.keys():
        return None
    for key,kind in fields.items():
        pattern = '[1-9]' if kind=='integer' else '[A-Z][0-9]{2}'
        if not re.fullmatch(pattern,values[key]):
            return None
    return (name,*(values[k] for k in fields))


def vote(proposals):
    """Strict majority of all assigned lanes. Early stop only on an irrevocable win."""
    counts = Counter()
    for i,answer in enumerate(proposals,1):
        if answer is not None:
            counts[answer] += 1
            if counts[answer] > len(proposals)//2:
                return answer,i
    return None,len(proposals)


def voting(a,arms):
    """Count complete assignments even if a majority would have arrived early."""
    all_jobs = []
    serial = []
    fallback = []
    decisions = {}
    api = {c.name:c for c in procedure.CASES} if arms[0].startswith('api-') else {}
    misses = {k:set() for k in arms}
    require(len(set(arms))==len(arms))
    for group in zip(*(a.jobs[k] for k in arms),strict=True):
        name = group[0].name
        require(all(j.name==name and j.decline==group[0].decline for j in group))
        require(len({j.run['prompt_sha256'] for j in group})==len(group))
        proposals = [canonical(k,j.text) for k,j in zip(arms,group,strict=True)]
        selected,n = vote(proposals)
        all_jobs.extend(group)
        serial.extend(group[:n])
        fallback.extend(group[2:n])
        # Grading begins only after the selection and dispatch budget are fixed.
        by_answer = {}
        for arm,p,j in zip(arms,proposals,group,strict=True):
            if j.grade!='pass':
                misses[arm].add(name)
            if p is None:
                require(j.grade=='format')
            else:
                require(by_answer.setdefault(p,j.grade)==j.grade)
        if selected is None:
            status = 'unresolved'
        elif by_answer[selected]=='pass':
            status = 'correct_decline' if group[0].decline else 'correct_positive'
        else:
            status = 'false_decline' if selected==DECLINE else 'wrong_positive'
        decisions[name] = dict(status=status,needed=n,valid=sum(p is not None for p in proposals),
                               any_correct=any(j.grade=='pass' for j in group))
        if api and selected is not None:
            c = api[name]
            verified = selected==canonical('api-exact',procedure.deterministic(c))
            require(verified==(status=='correct_positive'))
            decisions[name].update(preserves_values=selected[0]==name and sorted(selected[1:])==sorted(c.args.split()),
                                   preserves_bindings=verified)
    failed = sorted(set.intersection(*misses.values()))
    status = Counter(r['status'] for r in decisions.values())
    result = dict(arms=arms,jobs=len(decisions),status=dict(status),missed_by_all=failed,
                  any_correct=len(decisions)-len(failed),
                  pair_failures=[dict(arms=[x,y],cases=sorted(misses[x]&misses[y]))
                                 for x,y in combinations(arms,2)],
                  decisions=decisions,all_fresh=cost(all_jobs),serial_early_fresh=cost(serial))
    if all(k in a.warm for k in arms):
        result.update(all_reuse=cost([],[a.warm[k] for k in arms]),
                      first_two_reuse_then_fresh=cost(fallback,[a.warm[k] for k in arms[:2]]))
    return result


def transfer_check(a,votes,train,test,split):
    """Pick a single arm on development only. Reuse its name on a different group."""
    def objective(k):
        jobs = a.jobs[train[k]][:split]
        return -exact(jobs)['correct'],cost(jobs)['expert_bytes'],k
    index = min(range(len(train)),key=objective)
    # Migration split keeps four-argument cases together. The inventory
    # probes are separate files and include three matched negative controls.
    start = split if train==test else 0
    chosen = a.jobs[test[index]][start:]
    paired = Counter()
    for j in chosen:
        single = j.grade=='pass'
        majority = votes['decisions'][j.name]['status'].startswith('correct_')
        paired['both' if majority and single else 'single_only' if single else
               'majority_only' if majority else 'neither'] += 1
    return dict(development=train[index],selected=test[index],**exact(chosen),paired=dict(paired),
                single_fresh=cost(chosen),majority_fresh=cost([j for k in test for j in a.jobs[k][start:]]))


def replay(a):
    table = {}
    for arm,jobs in a.jobs.items():
        row = dict(**exact(jobs),fresh=cost(jobs))
        if arm in a.warm:
            b = a.warm[arm]
            row.update(reuse=cost([],[b]),prefix=b['prefix'],prefix_bytes=b['prefix_expert_bytes'])
        if arm in a.zero:
            row.update(no_rewind=cost([],[a.zero[arm]]))
        table[arm] = row
    queues = {k+'-'+mode:four_queues(a,k,mode) for k in ('schema','compact') for mode in ('off','low')}
    votes = {kind:voting(a,tuple(kind+'-'+arm for arm in INVENTORY)) for kind in ('inventory','transfer')}
    votes['migration'] = voting(a,('api-procedure','api-brief','api-compact','api-bare'))
    api = votes['migration']['arms']
    require([len(c.args.split()) for c in procedure.CASES]==[2]*4+[3]*4+[4]*4)
    checks = dict(migration=transfer_check(a,votes['migration'],api,api,8),
                  inventory=transfer_check(a,votes['transfer'],votes['inventory']['arms'],
                                           votes['transfer']['arms'],12))
    return dict(scope='Offline arithmetic from serial Strix receipts. No dispatch or concurrency measurement.',
                model=REVISION,console_qualified=False,branch_binary=BRANCH,slots=2618,slot_bytes=SLOT,
                inputs=a.hashes,arms=table,placements=queues,votes=votes,transfer_checks=checks,
                deterministic_migrations=sum(procedure.deterministic(c)==c.expected for c in procedure.CASES))


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,help='Additionally check the pinned tokenizer and template on every input')
    args = p.parse_args()
    print(json.dumps(replay(Archive(args.source)),indent=2,sort_keys=True,allow_nan=False))
