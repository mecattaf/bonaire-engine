"""Replay I/O donor hypotheses on archived exact selections. No model or console required."""
import argparse
from collections import Counter, OrderedDict
import json
from pathlib import Path

from engines.loyal.plan import EXPERTS, SLOT, capacity
from engines.loyal.replicas import stream
from engines.loyal.storage.workload import ROLES, expert_batches


def runs(ids):
    """Merge requested physical neighbors within one layer. Cap each run at four."""
    last = -2
    calls = width = 0
    for i in sorted(ids):
        if i != last + 1 or i % EXPERTS == 0 or width == 4:
            width = 0
            calls += 1
        width += 1
        last = i
    return calls


def aligned_bytes(i):
    """Size of the outward-rounded 4 KiB span for a single slot."""
    return ((i * SLOT % 4096 + SLOT + 4095) // 4096) * 4096


def predict(prompt, decode, slots, expected, threshold):
    """One historical hint per layer before its next route. No oracle.

    Select the most common previously observed nonresident with at least
    threshold observations. Ties prefer most recent use, then physical ID.
    Treat every match as on time, assume a separate one-slot staging window,
    and keep the actual demand stream, cache order and all router choices.
    """
    freq = Counter(key for token in prompt for key in stream(token))
    recent = OrderedDict.fromkeys(sorted(freq)[-slots:])
    last = {key: pos for pos, token in enumerate(prompt) for key in stream(token)}
    hints = hits = 0
    actual = []
    for pos, token in enumerate(decode):
        for layer, experts in enumerate(token):
            start = layer * EXPERTS
            hint = max((i for i in range(start, start + EXPERTS)
                        if i not in recent and freq[i] >= threshold),
                       key=lambda i: (freq[i], last[i], -i), default=None)
            hints += hint is not None
            missing = []
            for expert in experts:
                i = start + expert
                if i in recent:
                    recent.move_to_end(i)
                else:
                    if len(recent) == slots:
                        recent.popitem(last=False)
                    recent[i] = None
                    missing.append(i)
                freq[i] += 1
                last[i] = pos + len(prompt)
            hits += hint in missing
            if missing:
                actual.append((pos, missing))
    if actual != expected:
        raise ValueError('prediction changed demand trace')
    return dict(min_observations=threshold, hints=hints, useful_at_most=hits,
                additional_bytes_at_least=(hints-hits)*SLOT)


def compare(folder):
    def load(name):
        return [json.loads(line) for line in (folder / f'{name}.jsonl').read_text().splitlines()]

    limits = capacity(True)
    slots = limits['gpu_slots'] + limits['exclusive_host_slots']
    prefix = load('prefix')
    rows = {}
    for name in ROLES:
        branch = load(name)
        prompt, decode = prefix + branch[:-48], branch[-48:]
        batches = expert_batches(prompt, decode, slots)
        cold = {key for token in prompt for key in stream(token)}
        lengths = [aligned_bytes(i) for _, ids in batches for i in ids]
        chunks = {str(r): sum((n+r-1)//r for n in lengths) for r in (4096, 65536, 1048576)}
        rows[name] = dict(prefill_slots=len(cold), prefill_calls_cap4=runs(cold),
                          decode_misses=len(lengths),
                          decode_calls_cap4=sum(runs(ids) for _, ids in batches),
                          direct_bytes=sum(lengths), ideal_direct_chunks=chunks,
                          hints=[predict(prompt, decode, slots, batches, n) for n in (1, 2, 4)])
    return dict(roles=rows, expert_slots=slots, console_qualified=False,
                scope='Offline arithmetic on independent roles, one full prompt sweep then LRU. '
                      'Chunks assume exact aligned spans and no retries or caching. '
                      'Every optional prediction is charged, each immediate match is timely '
                      'and each unused hint is discarded after the target layer.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roles', type=Path)
    print(json.dumps(compare(parser.parse_args().roles), indent=2))
