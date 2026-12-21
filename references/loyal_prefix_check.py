"""Compare Pups question/tip reuse against identical cold executions on Strix."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from engines.loyal.plan import LAYERS, REVISION, TOP_K
from engines.loyal.prepare import verify
from references.loyal_kernel.routed import Routed
from references.loyal_prefix import PrefixLab, state_bytes
from references.loyal_roles import LabDense, ROLES, ROOT


def compare(lab, parts, candidates, skipped, profile):
    cold = lab.run(parts, save=True, **profile)
    hot = lab.run(parts, candidates=candidates, save=True, **profile)
    if (hot.skipped != skipped or hot.top != cold.top or cold.routes[skipped:] != hot.routes
            or len(cold.capture) != LAYERS + 1 or len(hot.capture) != len(cold.capture)
            or hot.snapshot.seal != cold.snapshot.seal):
        raise ValueError('prefix routing or state mismatch')
    for a, b in zip(cold.capture, hot.capture, strict=True):
        if a.shape != b.shape or a.dtype != b.dtype or a.tobytes() != b.tobytes():
            raise ValueError('prefix activation mismatch')
    unique = {(layer, e) for token in cold.routes[:skipped]
              for layer, ids in enumerate(token) for e in ids}
    return dict(skipped=skipped, executed=len(hot.routes), skipped_expert_selections=skipped*LAYERS*TOP_K,
                unique_prefix_slots=len(unique), exact_suffix_routes=True,
                exact_last_position_residuals=LAYERS, exact_logits=cold.capture[-1].size,
                exact_final_state=True, top5=hot.top,
                logits_sha256=hashlib.sha256(hot.capture[-1].tobytes()).hexdigest()), hot.snapshot


def check(source, bank, roles):
    checked = verify(source)
    lab = PrefixLab(LabDense(source), Routed(bank))
    profile = dict(template='roles-v1', execution='loyal-trace-v2-' + np.__version__)
    trials, base, tip = {}, None, None
    for role in ROLES:
        record = json.loads((roles / f'{role}.json').read_text())
        parts = [record['prefix_ids'], record['suffix_ids']]
        n = len(parts[0])
        if base is None:
            base = lab.run(parts[:1], save=True, **profile).snapshot
        trials[role], saved = compare(lab, parts, (base, tip) if tip else (base,), n, profile)
        if tip is None:
            tip = saved
            parts.append([trials[role]['top5'][0]])
            trials['follow_up'], _ = compare(lab, parts, (base, tip), tip.length, profile)
    return dict(scope='Strix CPU, in-process only, same chunk boundaries', revision=REVISION,
                checked_files=checked, profile=profile, trials=trials, prefix_tokens=base.length,
                prefix_arrays=sum(map(len, base.tensors)), tip_tokens=tip.length,
                tip_arrays=sum(map(len, tip.tensors)),
                tensor_bytes={str(n): state_bytes(n) for n in (base.length, tip.length, 2051, 16384)},
                console_qualified=False, inference_supported=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('bank', type=Path)
    parser.add_argument('--roles', type=Path, default=ROOT / 'roles')
    args = parser.parse_args()
    print(json.dumps(check(args.source, args.bank, args.roles), indent=2))
