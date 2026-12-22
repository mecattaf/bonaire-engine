# SPDX-License-Identifier: GPL-3.0-only
"""Validate the v2.2 native recurrence arithmetic and two short unrolled predictions."""
from pathlib import Path
import argparse
import json
import os
import platform
import subprocess
import numpy as np

from references.loyal_memory import bridge as b
from references.loyal_memory.procedure import sha
from references.loyal_memory.effort import LOOP, BINARY
from engines.loyal.plan import SLOT, TOP_K


def compare(raw, bridge):
    data = np.frombuffer(raw, '<f4').reshape(15, 2, 4, 2048)
    i = np.arange(16384).reshape((2, 4, 2048))
    u = ((31*i+5)%197-98).astype('f')/32
    v = ((17*i+7)%131-65).astype('f')/64
    rows = []
    for total, step in ((2, 1), (3, 1), (3, 2)):
        for layer in (None, *b.MIXERS):
            ref = np.stack([b.reference(bridge.tensors, a, d, step, total, layer)
                            for a, d in zip(u, v, strict=True)])
            delta = data[len(rows)] - ref
            peak = float(np.abs(delta).max())
            rel = float(np.linalg.norm(delta)/np.linalg.norm(ref))
            if not (peak < 1e-5 and rel < 1e-6):
                raise ValueError('bridge disagrees with FP64 reference')
            rows.append(dict(total=total, step=step, layer=layer, max_error=peak, relative_l2=rel))
    return rows


def summarize(path, depth):
    head, *events = map(json.loads, path.read_bytes().splitlines())
    if head['scope'] != 'Strix lab, synthetic telemetry' or head['slots'] != 2150 or len(events) != 4:
        raise ValueError('wrong lab fixture')
    rows = []
    for i, (fingerprint, event) in enumerate(zip(events[::2], events[1::2], strict=True)):
        if (event['console_qualified'] or event['positions'] != 54+i or
                event['expert_bytes_total']%SLOT or event['unique_total'] <= 0):
            raise ValueError('invalid native response')
        rows.append(dict(depth=depth, digest=fingerprint['scores_sha256'], top5=event['top5'],
                         expert_bytes=event['expert_bytes_total'], engram_bytes=event['engram_bytes_total'],
                         unique=event['unique_total'], peak_kib=event['peak_kib']))
    if rows[1]['unique'] - rows[0]['unique'] != TOP_K * depth:
        raise ValueError('wrong number of expert dispatches at feedback')
    return rows


def audit(folder, weights, control):
    binary = folder/'test-pups'
    if (platform.node() != 'strix-coordinator' or sha(binary) != LOOP or
            sha(control) != BINARY['stock']):
        raise ValueError('unexpected binary or host')
    env = {k:v for k,v in os.environ.items() if not k.startswith('PUPS_')}
    env.update(PUPS_BRIDGE=str(weights), PUPS_SLOTS='2150', PUPS_SCORES='1')
    probe = subprocess.check_output([binary.resolve(), '--check'], env=env)
    bridge = b.Bridge.load(weights/'ckpt.json', weights/'ckpt_best.safetensors')
    numbers = compare(probe, bridge)
    results = {key: summarize(folder/(key+'.jsonl'), depth)
               for key, depth in [('stock', 40), ('t1', 40), ('t2', 56), ('t3', 72)]}
    for i in range(2):
        stock = results['stock'][i]
        if (any(results['t1'][i][k] != stock[k] for k in stock if k != 'peak_kib') or
                len({row[i]['digest'] for row in results.values()}) != 3 or
                any(row[i]['engram_bytes'] != stock['engram_bytes'] for row in results.values())):
            raise ValueError('unexpected stock, recurrence or Engram control')
    failures = {}
    for key, changes, code in [('hot', dict(TEST_HOT='1'), 40), ('passes', dict(PUPS_PASSES='4'), 3),
                               ('slots', dict(PUPS_SLOTS='2618'), 2), ('cache', dict(PUPS_PREFIX='1'), 2),
                               ('stack', dict(PUPS_DSH_MODE='real'), 2)]:
        result = subprocess.run([binary.resolve(),'missing','missing','mock','missing','2'],
                                env={**env, 'PUPS_PASSES':'1', **changes}, capture_output=True)
        if result.stdout or result.returncode != code:
            raise ValueError('negative control failed')
        failures[key] = code
    return dict(scope='Strix lab, two public coding predictions per run. No deployment.',
                console_qualified=False, revision=b.REVISION, bridge=b.WEIGHTS, binary=LOOP,
                control=sha(control), slots=2150, checks=numbers, refusals=failures, results=results)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('folder', 'weights', 'control', 'output'):
        parser.add_argument(key, type=Path)
    opt = parser.parse_args()
    result = audit(opt.folder, opt.weights, opt.control)
    with opt.output.open('x') as out:
        print(json.dumps(result, indent=2, allow_nan=False), file=out)
