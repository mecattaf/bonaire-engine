# SPDX-License-Identifier: GPL-3.0-only
"""Replay v7 cache misses in GPU order from pinned native Strix traces.

python3 -IB batches.py /path/to/native
The input directory contains coding.routes and review.routes. Only the coding
case has PS4 counters. This is a work model, never a latency prediction.
"""
import argparse
from collections import Counter, OrderedDict
import hashlib
import json
from pathlib import Path

EVIDENCE = Path(__file__).resolve().parents[1] / 'evidence'
PINS = {
    'coding': (54, '98633d8e785f67967e72b13ebfad8e3ad0a9011a413b14d070360c1ec978c011'),
    'review': (164, '54a220a2d1da059235e3603b78630f697133fdf9eead16f6da612ef8bae9d2b5'),
}
GPU, HOST, AGE, SLOT = 1958 - 8, 2048, 64, 850688


def ordered(raw, positions):
    rows = sorted(tuple(map(int, line.split())) for line in raw.splitlines())
    if len(rows) != positions * 40:
        raise ValueError('incomplete route trace')
    for i, row in enumerate(rows):
        if (len(row) != 10 or row[:2] != divmod(i, 40) or len(set(row[2:])) != 8
                or not all(0 <= e < 256 for e in row[2:])):
            raise ValueError('malformed or duplicate route')
    return rows


class Cache:
    """Metadata equivalent of engines/loyal/cache.c stream() at the v7 sizes."""
    def __init__(self):
        self.gpu, self.host, self.hot = OrderedDict(), OrderedDict(), OrderedDict()
        self.tick = 0

    def protect(self, key):
        self.hot[key] = None
        if len(self.hot) > (GPU + HOST) * 3 // 4 - GPU:
            self.host[self.hot.popitem(last=False)[0]] = None

    def visit(self, row):
        self.tick += 1
        hits, missing = [], []
        for expert in row[2:]:
            key = row[1] * 256 + expert
            if key in self.gpu:
                self.gpu[key] = self.tick
                self.gpu.move_to_end(key)
            elif key in self.hot or key in self.host:
                hits.append(key)
            else:
                missing.append(key)
        reads = 0
        for key in hits:
            del (self.hot if key in self.hot else self.host)[key]
            if len(self.gpu) == GPU:
                if self.tick - next(iter(self.gpu.values())) < AGE * 40:
                    self.protect(key)
                    continue
                self.protect(self.gpu.popitem(last=False)[0])
                reads += 1
            self.gpu[key] = self.tick
        for key in missing:
            if len(self.host) + len(self.hot) == HOST:
                self.host.popitem(last=False)
            self.host[key] = None
        return len(missing), len(hits), reads


def summarize(events):
    # Each layer drains before the next. A 5..8 miss layer uses two batches.
    histogram = Counter()
    for misses, _, _ in events:
        for i in range(0, misses, 4):
            histogram[min(misses - i, 4)] += 1
    slots = sum(n * count for n, count in histogram.items())
    host = sum(e[1] for e in events)
    batches = sum(histogram.values())
    # One unit = one expert of parallelizable work on one lane. Only batches
    # of one or two experts split. A three-record batch still costs one unit.
    split = histogram[1] / 4 + histogram[2] / 2 + histogram[3] + histogram[4]
    return dict(layers=len(events), layers_with_misses=sum(e[0] > 0 for e in events),
                experts=slots, expert_bytes=slots * SLOT, hits_host=host,
                hits_gpu=len(events)*8 - slots - host, gpu_reads=sum(e[2] for e in events),
                gpu_writes=slots + host, batches=batches,
                batch_histogram={str(i): histogram[i] for i in range(1, 5)},
                occupied_lane_fraction=round(slots / (4*batches), 6) if batches else None,
                whole_record_rounds=batches, ideal_split_rounds=split)


def replay(rows, prompt):
    cache = Cache()
    result = {}
    for run in ('first', 'repeat'):
        events = [cache.visit(row) for row in rows]
        result[run] = dict(prompt=summarize(events[:prompt*40]),
                           feedback=summarize(events[prompt*40:]), total=summarize(events))
    return result


def report(directory):
    console = json.loads((EVIDENCE/'2026-12-22/loyal/ps4-gpu.json').read_text())['runs']['resident']
    result = dict(scope='Native Strix route replay. Only coding aggregate cache counters checked on PS4.',
                  gpu_persistent=GPU, host_slots=HOST, retention=AGE, readers=4,
                  units='One round costs one record per reader. Split batches of 1 or 2 evenly '
                        'over 4 readers. Ignores all fixed costs, contention and bandwidth limits. '
                        'No reduction in logical bytes, required checks or layer barriers.')
    for name, (prompt, pin) in PINS.items():
        raw = (directory / (name + '.routes')).read_bytes()
        if hashlib.sha256(raw).hexdigest() != pin:
            raise ValueError('unexpected native trace for ' + name)
        rows = ordered(raw, prompt + 7)
        stats = replay(rows, prompt)
        if name == 'coding':
            for run in ('first', 'repeat'):
                for phase, observed in [('total', console[run]),
                                        ('feedback', console[run]['feedback_counters'])]:
                    for key in ('expert_bytes', 'hits_gpu', 'hits_host', 'gpu_reads', 'gpu_writes'):
                        if stats[run][phase][key] != observed[key]:
                            raise ValueError(f'coding {run} {phase} differs on {key}')
        result[name] = dict(sha256=pin, prompt_positions=prompt, feedback_positions=7, **stats)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('native', type=Path)
    print(json.dumps(report(parser.parse_args().native), indent=2))
