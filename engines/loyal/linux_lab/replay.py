# SPDX-License-Identifier: GPL-3.0-only
"""Recover the actual layer-prefill and feedback requests, then replay small samples."""
import argparse
from collections import Counter, OrderedDict
from hashlib import sha256
import json
from pathlib import Path
import platform
from statistics import median
import struct
import subprocess

from engines.loyal.plan import EXPERTS, LAYERS, SLOT, TOP_K

ROOT = Path(__file__).resolve().parents[3]
CHECKS = ROOT / 'qualification/evidence/2026-12-21/loyal/layer'
BINARY = '2f27c4ae7d368a96d506e7162e759b1e14831abf8e2f561292d918f047e74d3d'
PAGE = 4096
WIDTH = 64
ARMS = ('stock', 'fused', 'stage', 'cut128')


def require(ok):
    if not ok:
        raise ValueError('inconsistent Linux reader replay')


def packed(jobs):
    out = bytearray()
    for ids in jobs:
        require(1 <= len(ids) <= 8 and len(ids) == len(set(ids)) and
                all(0 <= i < LAYERS * EXPERTS for i in ids))
        out.extend(struct.pack('<9I', len(ids), *ids, *([0] * (8 - len(ids)))))
    return bytes(out)


def requests(raw, n, feedback, slots):
    """Match ExpertCache, including decay order, the last trim and all hits before inserts."""
    require(512 <= slots <= 4096 and 1 <= n <= 16384 - feedback and 0 <= feedback <= 63)
    require(len(raw) == (n + feedback) * LAYERS * EXPERTS)
    decay = .5 ** (1 / min(32., max(4., 1.5 * slots / 320.)))
    base = slots - EXPERTS
    prompt = []
    resident = {}
    for layer in range(LAYERS):
        seen = set()
        scores = [0.] * EXPERTS
        for start in range(0, n, WIDTH):
            count = min(n - start, WIDTH)
            factor = decay ** count
            scores = [x * factor for x in scores]
            before = len(seen)
            selected = set()
            for t in range(count):
                pos = (layer * n + start + t) * EXPERTS
                row = raw[pos:pos + TOP_K]
                require(len(set(row)) == TOP_K)
                weight = decay ** (count - 1 - t)
                for k in row:
                    selected.add(k)
                    scores[k] += weight
            missing = sorted(layer * EXPERTS + e for e in selected - seen)
            seen.update(selected)
            require(len(missing) == len(seen) - before)
            prompt.extend(missing[i:i+8] for i in range(0, len(missing), 8))
        cap = base // LAYERS + (layer < base % LAYERS)
        for e in sorted(seen, key=lambda e: (-scores[e], e))[:cap]:
            resident[layer * EXPERTS + e] = scores[e]
    cache = OrderedDict.fromkeys(sorted(resident, key=lambda e: (resident[e], e)))
    steps = []
    for t in range(feedback):
        batches = []
        for layer in range(LAYERS):
            pos = ((n + t) * LAYERS + layer) * EXPERTS
            row = raw[pos:pos + TOP_K]
            require(len(set(row)) == TOP_K)
            missing = []
            for item in sorted(row):
                key = layer * EXPERTS + item
                if key in cache:
                    cache.move_to_end(key)
                else:
                    missing.append(key)
            if missing:
                batches.append(missing)
            for key in missing:
                if len(cache) == slots:
                    cache.popitem(last=False)
                cache[key] = None
        steps.append(batches)
    return prompt, steps


def adjacent(jobs):
    """Best possible pure combining within the submitted miss batches.

    Only increasing, consecutive record IDs in the same batch can share
    a preadv without changing order, adding gaps or touching extra data.
    """
    lengths = Counter()
    spans = []
    for batch in jobs:
        start = 0
        for i, key in enumerate(batch):
            if i + 1 == len(batch) or batch[i+1] != key + 1:
                size = i - start + 1
                lengths[size] += 1
                spans.append(((batch[start]*SLOT) % PAGE + size*SLOT + PAGE-1)//PAGE)
                start = i + 1
    return dict(preadv_count=len(spans), run_lengths=dict(sorted(lengths.items())),
                max_request_bytes=max(lengths, default=0) * SLOT,
                cold_units_if_each_preadv_independent={
                    f'{cap*4}KiB': sum((p + cap - 1) // cap for p in spans)
                    for cap in (1, 32, 256)})


def describe(jobs):
    """Page geometry only. No prediction of actual Linux cache misses or RPC traffic."""
    ids = [e for batch in jobs for e in batch]
    pages = [((k * SLOT) % PAGE + SLOT + PAGE - 1) // PAGE for k in ids]
    distinct = end = 0
    for key in sorted(set(ids)):
        a, b = key * SLOT // PAGE, ((key + 1) * SLOT + PAGE - 1) // PAGE
        distinct += b - max(a, end)
        end = b
    byte_count = len(ids) * SLOT
    return dict(records=len(ids), bytes=byte_count, distinct_records=len(set(ids)),
                jobs=len(jobs), batch_counts=dict(sorted(Counter(map(len, jobs)).items())),
                sha256=sha256(packed(jobs)).hexdigest(), distinct_pages=distinct,
                page_spans=dict(sorted(Counter(pages).items())),
                preads_cut128=sum((p + 31) // 32 for p in pages),
                cold_units_if_each_pread_independent={
                    f'{cap*4}KiB': sum((p + cap - 1) // cap for p in pages)
                    for cap in (1, 32, 256)},
                contiguous_only_hypothesis=adjacent(jobs),
                removed_staging_copy_bytes=byte_count,
                depth4_stock_waves=sum((len(ids)+3)//4 for ids in jobs))


def trace(stripe, n):
    receipt = (CHECKS / f'check-{n}.json').read_bytes()
    check = json.loads(receipt)
    require(check['layer'] == BINARY and check['console_qualified'] is False)
    ref, = (r for r in check['results'] if r['name'] == 'layer')
    slots, feedback = ref['slots'], ref['feedback']
    require(ref['positions'] == n and ref['chunks'] == (n+63)//64)
    path = stripe / f'layer-{n}.ranks'
    require(path.stat().st_size == (n + feedback) * LAYERS * EXPERTS)
    raw = path.read_bytes()
    trial = path.with_suffix('.jsonl').read_bytes()
    require(sha256(raw).hexdigest() == ref['raw_ranks_sha256'] and
            sha256(trial).hexdigest() == ref['trial_sha256'])
    rows = list(map(json.loads, trial.splitlines()))[3::2]
    require(len(rows) == feedback + 1)
    prompt, steps = requests(raw, n, feedback, slots)
    total = sum(map(len, prompt))
    require(total == ref['cold_floor'] == ref['prefill_fills'])
    for i, row in enumerate(rows):
        if i:
            total += sum(map(len, steps[i-1]))
        require(row['positions'] == n+i and row['expert_bytes_total'] == total*SLOT)
    require(total * SLOT == ref['expert_bytes'])
    jobs = [job for step in steps for job in step]
    return (dict(prompt=n, feedback=feedback, slots=slots, check_sha256=sha256(receipt).hexdigest(),
                 prefill=describe(prompt), decode=describe(jobs), combined=describe(prompt + jobs)),
            prompt, jobs)


def prefix(jobs, limit):
    """Never split a native miss batch at the sample boundary."""
    sample = []
    for job in jobs:
        if len(job) > limit:
            break
        sample.append(job)
        limit -= len(job)
    require(sample)
    return sample


def summarize(rows, depth, sample):
    require(len(rows) == 32)
    result = {}
    for i in range(8):
        batch = rows[4*i:4*i+4]
        require({r['arm'] for r in batch} == set(ARMS))
        for r in batch:
            require(r['depth'] == depth and r['round'] == i and r['calls'] == sample['jobs']
                    and r['exact'] is True and r['untimed_scatter_exact'] is True
                    and r['bytes'] == sample['bytes']
                    and r['wall_ns'] > 0 and r['cpu_ns'] > 0)
    stock = [r['wall_ns'] for r in rows if r['arm'] == 'stock']
    for arm in ARMS:
        events = [r for r in rows if r['arm'] == arm]
        wall = [r['wall_ns'] for r in events]
        result[arm] = dict(median_ms=round(median(wall)/1e6, 3),
                           median_cpu_ms=round(median(r['cpu_ns'] for r in events)/1e6, 3),
                           range_ms=[round(f(wall)/1e6, 3) for f in (min, max)],
                           wins_vs_stock=sum(t < s for t, s in zip(wall, stock, strict=True))
                           if arm != 'stock' else 0)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pups', type=Path)
    parser.add_argument('binary', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    require(platform.node() == 'strix-coordinator')
    results = []
    samples = {}
    for n in (443, 4096, 16320):
        summary, prompt, steps = trace(args.pups/'stripe', n)
        results.append(summary)
        if n == 443:
            samples = dict(prefill=prefix(prompt, 32), feedback=prefix(steps, 40))
    timings = {}
    for name, jobs in samples.items():
        sample = describe(jobs)
        runs = []
        for depth in (1, 4):
            proc = subprocess.run([args.binary.resolve(), args.pups/'bank', str(depth)],
                                  input=packed(jobs), capture_output=True, check=True, timeout=90)
            require(not proc.stderr)
            rows = list(map(json.loads, proc.stdout.splitlines()))
            runs.append(dict(depth=depth, summary=summarize(rows, depth, sample), raw=rows))
        timings[name] = dict(sample=sample, runs=runs)
    report = dict(scope='Strix buffered local warm reads. Timing includes verification and dispatch. '
                        'No network, inference, cold-cache or console result.',
                  console_qualified=False, layer=BINARY, kernel=platform.release(),
                  binary_sha256=sha256(args.binary.read_bytes()).hexdigest(),
                  traces=results, timings=timings)
    with args.out.open('x') as out:
        print(json.dumps(report, indent=2, allow_nan=False), file=out)
    print(json.dumps({k: [r['summary'] for r in s['runs']] for k, s in timings.items()}, indent=2))


if __name__ == '__main__':
    main()
