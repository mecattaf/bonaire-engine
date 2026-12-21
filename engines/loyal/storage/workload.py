"""Emit bounded ID-only input for the attended storage probe. No model bytes."""
import argparse
from collections import OrderedDict
import hashlib
import json
from pathlib import Path
import struct

from engines.loyal.engram import GROUP, PAGES, ROWS, SHARDS
from engines.loyal.plan import EXPERTS, SLOT, capacity, report
from engines.loyal.replicas import replay, stream

ROLES = ('implement', 'review', 'test', 'design')
SMALL = '32a811fded0e6cd4a4cd35b77e38e6804b5ba7acce40f4f1f039e4331a2aa98f'
BATCH = struct.Struct('<10I')


def expert_batches(prompt, generated, slots):
    """Batched prompt in physical order, then serial LRU misses per layer."""
    report(prompt + generated)
    ids = {i for token in prompt for i in stream(token)}
    recent = OrderedDict.fromkeys(sorted(ids)[-slots:])
    totals = []
    batches = []
    for pos, token in enumerate(generated):
        count = 0
        for layer, experts in enumerate(token):
            missing = []
            for expert in experts:
                key = layer * EXPERTS + expert
                if key in recent:
                    recent.move_to_end(key)
                else:
                    if len(recent) == slots:
                        recent.popitem(last=False)
                    recent[key] = None
                    missing.append(key)
            if missing:
                batches.append((pos, missing))
                count += len(missing)
        totals.append(count)
    if replay(prompt, generated, slots)['misses_per_step'] != totals:
        raise ValueError('inconsistent reference miss trace')
    return batches


def page_batches(rows):
    """One read per unique page within each token, without simulating a page cache."""
    batches = []
    for pos, ids in enumerate(rows):
        if len(ids) != 16 or any(i < 0 or i >= ROWS * SHARDS for i in ids):
            raise ValueError('expected 16 valid Engram rows')
        pages = sorted({int(i // ROWS * PAGES + (i % ROWS) // GROUP) for i in ids})
        for i in range(0, len(pages), 8):
            batches.append((pos, pages[i:i + 8]))
    return batches


def write_batches(path, batches, size):
    data = b''.join(BATCH.pack(pos, len(ids), *ids, *([0] * (8 - len(ids))))
                    for pos, ids in batches)
    with path.open('xb') as f:
        f.write(data)
    count = sum(len(ids) for _, ids in batches)
    return dict(records=count, batches=len(batches), logical_bytes=count * size,
                unique_records=len({i for _, ids in batches for i in ids}),
                batch_sizes={i: sum(len(ids) == i for _, ids in batches) for i in range(1, 9)},
                trace_sha256=hashlib.sha256(data).hexdigest())


def prepare(source, folder, out):
    from references.loyal_trace import BASE, Dense, ngram_ids

    with (source / 'small.safetensors').open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != SMALL:
            raise ValueError('unexpected ngram metadata file')
    dense = Dense(source)
    args = [dense.get(BASE + 'layers.1.ple.ple_embedding.' + name)
            for name in ('layer_multipliers', 'ngram_heads_vocab_sizes', 'ngram_heads_offsets')]

    def routes(name):
        return [json.loads(line) for line in (folder / f'{name}.jsonl').read_text().splitlines()]

    limits = capacity(True)
    slots = limits['gpu_slots'] + limits['exclusive_host_slots']
    prefix = routes('prefix')
    out.mkdir(exist_ok=False)
    roles = {}
    for name in ROLES:
        data = json.loads((folder / f'{name}.json').read_text())
        prompt = data['prefix_ids'] + data['suffix_ids']
        generated = data['generated_ids']
        full = prefix + routes(name)
        if (len(prefix) != len(data['prefix_ids']) or len(generated) != 48 or
                len(full) != len(prompt) + len(generated)):
            raise ValueError('invalid role trace length')
        pages = page_batches(ngram_ids(prompt + generated, *args)[len(prompt):])
        bank = expert_batches(full[:len(prompt)], full[len(prompt):], slots)
        roles[name] = dict(pages=write_batches(out / f'{name}.pages', pages, 4096),
                           bank=write_batches(out / f'{name}.bank', bank, SLOT))
    return dict(expert_slots=slots, generated_positions=48, roles=roles,
                scope='Storage input only. Decode misses after layer-batched prefill. '
                      'The expert budget is an optimistic model, not an allocation. '
                      'Page requests reuse only within each token.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('roles', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    print(json.dumps(prepare(args.source, args.roles, args.output), indent=2))
