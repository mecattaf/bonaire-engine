"""Compare complete Pups GPU steps with the short text CPU reference."""
import argparse
import json
from pathlib import Path

import numpy as np

from engines.loyal.plan import REVISION
from engines.loyal.prepare import verify
from references.loyal import error_metrics
from references.loyal_gpu.device import Device, ROOT, digest
from references.loyal_gpu.step import Graph, ENGRAM
from references.loyal_kernel.routed import Routed
from references.loyal_roles import LabDense
from references.loyal_trace import trace


def compare(graph, tokens, generate, reference):
    """Use GPU-selected tokens for both paths. No route or activation forcing."""
    d = graph.dev
    cpu_state = {}
    devices = []
    observed = []
    ids_diff = []
    h_errors = []
    gate_errors = []
    for pos in range(len(tokens) + generate):
        if pos < len(tokens):
            token = tokens[pos]
        elif devices[-1]['top5'][0] not in (248044, 248046):
            token = devices[-1]['top5'][0]
        else:
            break
        ids, logits, hidden, router = graph.append(token, capture=True)
        snapshots, tail = [], []
        routes, expected = trace(d.dense, reference, [token], cpu_state, tail, snapshots)
        score = snapshots.pop()
        top = np.argsort(-logits)[:5].tolist()
        cpu_route = np.asarray(routes[0])
        layer_errors = np.flatnonzero((cpu_route != ids).any(axis=1)).tolist()
        set_errors = np.flatnonzero((np.sort(cpu_route) != np.sort(ids)).any(axis=1)).tolist()
        ids_diff.append(int((cpu_route != ids).sum()))
        h_errors.append([error_metrics(a, b.ravel())['relative_l2']
                         for a, b in zip(hidden, snapshots, strict=True)])
        gate_errors.append([error_metrics(a, b)['relative_l2']
                            for a, b in zip(router, tail, strict=True)])
        result = dict(position=pos, token=token, top5=top, cpu_top5=expected,
                      route_order_differences=layer_errors, route_set_differences=set_errors,
                      logit_error=error_metrics(logits, score))
        devices.append(result)
        observed.append(ids)
    hidden = np.array(h_errors)
    gate = np.array(gate_errors)
    return dict(prompt_tokens=len(tokens), positions=len(devices),
                greedy_ids=[r['token'] for r in devices[len(tokens):]],
                top1_matches=sum(r['top5'][0] == r['cpu_top5'][0] for r in devices),
                top5_matches=sum(r['top5'] == r['cpu_top5'] for r in devices),
                ordered_expert_ids=np.asarray(observed).size, mismatched_ids=sum(ids_diff),
                changed_route_sets=sum(len(r['route_set_differences']) for r in devices),
                vocabulary_size=len(logits), logits_compared=len(logits) * len(devices),
                max_hidden_relative_l2_by_layer=hidden.max(axis=0).tolist(),
                max_router_relative_l2_by_layer=gate.max(axis=0).tolist(),
                max_logit_relative_l2=max(r['logit_error']['relative_l2'] for r in devices),
                details=devices)


def binding():
    paths = ['references/loyal_gpu/' + file for file in ('device.py', 'experts.py', 'step.py', 'check.py', 'index.py')]
    paths += ['references/loyal_trace.py', 'references/loyal_index.py', 'references/loyal_kernel/routed.c',
              'references/loyal_kernel/routed.py', 'common/hash.c', 'engines/loyal/cache.c',
              'engines/loyal/readers.c', 'engines/loyal/bank.c', 'engines/loyal/index.c',
              'references/loyal_index_native.py', 'references/loyal_roles.py', 'engines/loyal/engram.py']
    return {p: digest(ROOT / p) for p in paths}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('source', 'bank', 'pages', 'lab', 'tokens'):
        parser.add_argument(key, type=Path)
    parser.add_argument('--gpu-slots', type=int, default=1958)
    parser.add_argument('--host-slots', type=int, default=3625)
    parser.add_argument('--readers', type=int, choices=[1, 2, 4], default=4)
    parser.add_argument('--generate', type=int, default=0)
    parser.add_argument('--indexed', action='store_true',
                        help='exercise the native selector and tiled gather on the same short prompt')
    args = parser.parse_args()
    tokens = json.loads(args.tokens.read_text())
    if not tokens or args.generate < 0 or len(tokens) + args.generate > 2048:
        parser.error('expected 1..2048 positions')
    checked = verify(args.source)
    reference = Routed(args.bank)
    d = Device(args.lab, LabDense(args.source))
    try:
        g = Graph(d, args.bank, args.pages, args.gpu_slots, args.host_slots,
                  args.readers, indexed=args.indexed)
        try:
            result = compare(g, tokens, args.generate, reference)
            result.update(device=d.hip.name, revision=REVISION, verified_sources=checked,
                          pages_sha256=ENGRAM, gpu_slots=args.gpu_slots, host_slots=args.host_slots,
                          readers=args.readers, indexed=args.indexed,
                          verified_slot_reads=g.experts.reads,
                          modules=d.hashes, launches=d.launches, source_sha256=binding(),
                          console_qualified=False, recall_16k_verified=False,
                          reference='GPU trajectory vs CPU packed oracle on the same tokens, FP16 KV')
            print(json.dumps(result, indent=2))
        finally:
            g.close()
    finally:
        d.close()


if __name__ == '__main__':
    main()
