"""Cross-check incremental routes against one-shot CPU execution with paged Engram."""
import argparse
import json
from pathlib import Path

import numpy as np

from engines.loyal.engram import GROUP, ROWS, TRITS, WIDTH, PAGE, read_rows
from engines.loyal.prepare import verify
from references.loyal import _bf16
from references.loyal_kernel.routed import Routed
from references.loyal_roles import LabDense, ROOT
from references.loyal_trace import trace


class Paged(LabDense):
    def __init__(self, path, fd):
        super().__init__(path)
        self.fd = fd

    def lookup(self, ids):
        rows = {}
        original, compact = set(), set()
        keys = np.unique(ids).tolist()
        for key, (raw, phase, scale) in zip(keys, read_rows(self.fd, keys), strict=True):
            shard, row = divmod(key, ROWS)
            a, b = row * WIDTH // 5, ((row + 1) * WIDTH - 1) // 5
            original.update((shard, p // PAGE) for p in (a, b, TRITS+2*row, TRITS+2*row+1))
            compact.add((shard, row // GROUP))
            trits = (np.frombuffer(raw, dtype='u1')[:, None] // (1, 3, 9, 27, 81) % 3 - 1)
            v = trits.ravel()[phase:phase+WIDTH].astype(np.float32)
            rows[key] = v * max(float(np.frombuffer(scale, dtype='<f2')[0]), 1e-8)
        out = _bf16(np.stack([rows[int(i)] for i in ids.ravel()])).reshape(len(ids), -1)
        if not np.array_equal(out.view('u4'), super().lookup(ids).view('u4')):
            raise ValueError('paged lookup disagrees with raw donor')
        self.stats = dict(distinct_rows=len(rows), source_pages=len(original),
                          packed_pages=len(compact), lookup_bit_equal=True)
        return out


def check(source, bank, pages, runs):
    verify(source)
    result = {}
    with pages.open('rb') as f:
        dense, routed = Paged(source, f.fileno()), Routed(bank)
        for name in ('coding', 'review'):
            tokens = json.loads((ROOT / (name + '.json')).read_text())
            routes, top = trace(dense, routed, tokens)
            ref = [json.loads(row) for row in (ROOT / (name + '.jsonl')).read_text().splitlines()]
            if routes != ref or top != json.loads((ROOT / (name + '-report.json')).read_text())['final_top5']:
                raise ValueError(f'changed reference output for {name}')
            result[name] = dict(dense.stats, routes_equal=True, final_top5_equal=True)
        # Compare the incremental continuation with teacher-forcing the same
        # tokens in a single batch. GEMV/GEMM rounding may perturb near ties.
        record = json.loads((runs / 'implement.json').read_text())
        tokens = record['prefix_ids'] + record['suffix_ids'] + record['generated_ids']
        ref = [json.loads(row) for part in ('prefix', 'implement')
               for row in (runs / (part + '.jsonl')).read_text().splitlines()]
        routes, top = trace(dense, routed, tokens)
        changed = sum(set(x) != set(y) for t, u in zip(routes, ref, strict=True)
                      for x, y in zip(t, u, strict=True))
        result['implement'] = dict(dense.stats, positions=len(tokens), layers=len(tokens)*40,
                                   different_top8_sets=changed, batch_top5=top,
                                   incremental_top5=record['next_top5'])
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('source', 'bank', 'pages', 'runs'):
        parser.add_argument(key, type=Path)
    print(json.dumps(check(**vars(parser.parse_args())), indent=2))
