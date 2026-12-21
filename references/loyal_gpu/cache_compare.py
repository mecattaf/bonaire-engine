"""Compare complete logit and route bytes of two native expert placements on Strix."""
import argparse
import hashlib
import json
from pathlib import Path
import time

import numpy as np

from engines.loyal.plan import REVISION, SLOT
from engines.loyal.prepare import verify
from references.loyal_gpu.device import Device
from references.loyal_gpu.portable import Native


def measure(source, cache, modules, tokens, use_age):
    dev = Device(modules, None)
    model = None
    try:
        model = Native(dev, source, cache)
        if use_age:
            model.age32()
        routes = hashlib.sha256()
        logits = hashlib.sha256()
        start = time.monotonic()
        for i, tok in enumerate(tokens):
            ids, scores = model.step(i, tok)
            routes.update(ids)
            logits.update(scores)
        row = dict(seconds=time.monotonic()-start, positions=len(tokens),
                   logits_sha256=logits.hexdigest(), routes_sha256=routes.hexdigest(),
                   expert_bytes=int(model.counters[0]), engram_bytes=int(model.counters[1]),
                   last_top5=np.argsort(-scores)[:5].tolist())
        if use_age:
            t = row['transfers'] = model.transfers()
            assert t['file'] * SLOT == row['expert_bytes']
            assert t['file'] + t['host_hit'] == t['gpu_writes']
            assert t['gpu_hit'] + t['gpu_writes'] == len(tokens)*40*8
        return row
    finally:
        if model:
            model.close()
        dev.close()


def compare(source, cache, modules, folder):
    checked = verify(source)
    runs = {}
    for name in ('coding', 'review'):
        ids = json.loads((folder / (name+'.json')).read_text())
        modes = ['lru', 'age32']
        if name == 'review':
            modes.reverse()
        rows = {k: measure(source, cache, modules, ids, k == 'age32') for k in modes}
        for field in ('logits_sha256', 'routes_sha256', 'engram_bytes'):
            if rows['age32'][field] != rows['lru'][field]:
                raise ValueError(f'{name} mismatch in {field}')
        runs[name] = rows
    return dict(revision=REVISION, verified=checked, console_qualified=False,
                scope='Strix HIP source equivalents, 1958 GPU slots and 3400 host slots. '
                      'Cold application slots. Uncontrolled filesystem cache. No console timings.',
                runs=runs)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'cache', 'modules', 'folder'):
        parser.add_argument(name, type=Path)
    print(json.dumps(compare(**vars(parser.parse_args())), indent=2))
