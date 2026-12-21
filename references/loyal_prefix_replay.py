"""Price one immutable prefix in displaced expert slots on recorded CPU routes."""
import argparse
from collections import OrderedDict
from itertools import permutations
import json
from pathlib import Path

from engines.loyal.plan import SLOT, capacity, report
from engines.loyal.replicas import stream
from references.loyal_prefix import state_bytes
from references.loyal_roles import ROLES, ROOT


def batches(rows, width):
    """Lock the recorded expert choices. Read one copy per layer per batch."""
    return tuple(tuple(sorted({k for row in rows[i:i+width] for k in stream(row)}))
                 for i in range(0, len(rows), width))


def replay(prefix, jobs, order, budget, *, independent=False, snapshot=False):
    """File miss count with a purely simulated LRU across all resident slots."""
    if independent and snapshot:
        raise ValueError('independent workers must prefill their own prefix')
    lru = OrderedDict()

    def charge(groups):
        count = 0
        for keys in groups:
            for k in keys:
                if k in lru:
                    lru.move_to_end(k)
                else:
                    if len(lru) == budget:
                        lru.popitem(last=False)
                    count += 1
                    lru[k] = None
        return count

    totals = [0, 0, 0]
    for i, name in enumerate(order):
        if independent:
            lru.clear()
        if not snapshot or i == 0:
            totals[0] += charge(prefix)
        prompt, decode = jobs[name]
        totals[1] += charge(prompt)
        totals[2] += charge(decode)
    return dict(prefix_misses=totals[0], suffix_misses=totals[1], decode_misses=totals[2],
                total_misses=sum(totals), expert_bytes=sum(totals)*SLOT)


def study(folder):
    def read(name):
        return [json.loads(row) for row in (folder / (name + '.jsonl')).read_text().splitlines()]

    plan = capacity(True)
    slots = plan['gpu_slots'] + plan['exclusive_host_slots']
    prefix = read('prefix')
    jobs, tokens = {}, None
    for name in ROLES:
        meta = json.loads((folder / f'{name}.json').read_text())
        if tokens is None:
            tokens = meta['prefix_ids']
        rows = read(name)
        n = len(meta['suffix_ids'])
        if (len(tokens) != len(prefix) or tokens != meta['prefix_ids'] or not n
                or len(rows) - n != len(meta['generated_ids'])):
            raise ValueError('unexpected role traces')
        report(prefix + rows)
        jobs[name] = (rows[:n], tuple(tuple(stream(r)) for r in rows[n:]))
    reserved = sum(state_bytes(len(prefix)).values())
    cost = (reserved + SLOT - 1) // SLOT
    runs = {}
    for width in (len(prefix), 64):
        pre = batches(prefix, width)
        work = {name: (batches(p, width), d) for name, (p, d) in jobs.items()}
        cases = {}
        for tag in ('independent', 'warm', 'snapshot'):
            budget = slots - (cost if tag == 'snapshot' else 0)
            outcomes = [replay(pre, work, order, budget, independent=tag == 'independent',
                               snapshot=tag == 'snapshot') for order in permutations(ROLES)]
            cases[tag] = dict(slots=budget, listed_order=outcomes[0], permutations=len(outcomes),
                              min_bytes=min(o['expert_bytes'] for o in outcomes),
                              max_bytes=max(o['expert_bytes'] for o in outcomes))
        runs[str(width)] = cases
    return dict(scope='Simulated physical-order prefill per chunk, ordered decode, exclusive LRU',
                order=list(ROLES), prefix_tokens=len(prefix), tensor_bytes=reserved,
                displaced_slots=cost, by_max_prompt_chunk=runs, console_qualified=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--roles', type=Path, default=ROOT / 'roles')
    args = parser.parse_args()
    print(json.dumps(study(args.roles), indent=2))
