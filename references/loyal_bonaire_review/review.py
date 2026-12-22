# SPDX-License-Identifier: GPL-3.0-only
"""Replay the Pups BNE graph on CPU. No model weights or GPU access."""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
DATA = ROOT / 'qualification/evidence/2026-12-21/loyal'
RECEIPTS = ROOT / 'qualification/evidence/2026-12-22/loyal/bonaire_review'
ROLES = ('design', 'implement', 'test', 'review')
COUNTERS = ('file', 'uswc_read', 'uswc_write')
WIDTHS = (1, 7, 8, 15, 16, 31, 32)
SOURCES = ('references/loyal_bonaire_review/schedule.c', 'engines/loyal/bonaire/graph.c',
           'engines/common/engine.c', 'engines/loyal/readers.c', 'engines/loyal/index.c')


def build(binary, *, flags=()):
    stream = (ROOT / 'engines/common/stream.c').read_text()
    arena = ''.join((ROOT / 'engines/loyal/bonaire/arena.c').read_text().split())
    if ('BEGIN_WORDS = 64, CALL_WORDS = 64, END_WORDS = 64' not in stream
            or '(s->current_args + 63) & ~(size_t)63' not in stream
            or 'a->ib,sizeof(a->ib)/sizeof(a->ib[0]),policy,ctx,e)' not in arena
            or '16384,4096,BNR_GTT_USWC,BNR_KERNARGS' not in arena):
        raise ValueError('review stream geometry before replaying')
    compiler = os.environ.get('BONAIRE_LOYAL_CLANG', os.environ.get('CC', 'cc'))
    cmd = [compiler, '-std=c11', '-O2', '-ffp-contract=off', '-ffunction-sections',
           '-fdata-sections', '-Wl,--gc-sections', '-Wall', '-Wextra', '-Werror',
           '-Idevice', '-Idiag', '-Iengines/common', '-Iengines/loyal', '-Iengines/loyal/bonaire',
           *SOURCES, '-pthread', '-lm', *flags, '-o', binary]
    subprocess.run(cmd, check=True, cwd=ROOT)


def rows(path):
    out = bytearray()
    for line in path.read_text().splitlines():
        token = json.loads(line)
        if not isinstance(token, list) or len(token) != 40:
            raise ValueError(f'bad layer count in {path.name}')
        for layer in token:
            if (not isinstance(layer, list) or len(layer) != 8
                    or any(type(v) is not int or not 0 <= v < 256 for v in layer)
                    or len(set(layer)) != 8):
                raise ValueError(f'bad IDs in {path.name}')
            out.extend(layer)
    return bytes(out)


def fixtures():
    meta = json.loads((DATA / 'roles/replay.json').read_text())
    prefix = rows(DATA / 'roles/prefix.jsonl')
    if len(prefix) != 320 * meta['shared_prefix_positions']:
        raise ValueError('prefix size')
    for role in ROLES:
        desc = meta['roles'][role]
        data = prefix + rows(DATA / 'roles' / (role + '.jsonl'))
        yield 'roles/' + role, data, desc['prompt_positions'], desc['lru']['decoded_positions']
    for name, n in [('coding', 54), ('review', 164)]:
        yield name, rows(DATA / (name + '.jsonl')), n, 0


def run(binary, data, prompt, decode=0, *, first=0, width=1, mode='lru', reject=None):
    cmd = [binary, str(width), str(first), str(prompt), str(decode), mode]
    proc = subprocess.run(cmd, input=data, capture_output=True)
    message = proc.stderr.decode().strip()
    if reject is not None:
        if proc.returncode != 2 or message != reject or proc.stdout:
            raise ValueError((mode, proc.returncode, message, reject))
        return message
    if proc.returncode or message:
        raise ValueError((mode, proc.returncode, message))
    result = json.loads(proc.stdout)
    for phase, n, heads in [('prompt', prompt, 1), ('decode', decode, decode)]:
        c = result[phase]
        if (c['positions'] != n or c['state_updates'] != 81 * n or c['logits'] != heads
                or c['calls'] != 1339 * n + 6 * heads or c['checked_slots'] != 320 * n
                or c['index_appends'] != 10 * n or c['route'] != 40 * c['tiles']
                or c['finish'] != c['tiles'] or c['stream_floor'] * 62 < c['calls']
                or (phase == 'decode' and c['tiles'] != n)):
            raise ValueError((phase, c))
    return result


def compare_prior(result, prior, name, mode):
    policy = 'stream_lru' if mode == 'lru' else 'stream_age_32'
    if name.startswith('roles/'):
        refs = prior['roles'][name.split('/')[1]][policy]
        expected = dict(prompt=refs['prefill_slots'], decode=refs['decode_slots'])
    else:
        expected = dict(prompt=prior['independent_prompts'][name][policy])
    for phase, counters in expected.items():
        for key in COUNTERS:
            if result[phase][key] != counters.get(key, 0):
                raise ValueError((name, phase, key, result[phase], counters))


def summarize(records):
    answer = {}
    for phase in ('prompt', 'decode'):
        total = Counter()
        for role in ROLES:
            total.update(records['roles/' + role][phase])
        answer[phase] = dict(total)
    return answer


def sweep(binary, trials, cases):
    results = []
    for width in range(1, 33):
        if width in WIDTHS:
            total = trials[f'age-tile/{width}']['four_roles']
        else:
            records = {name: run(binary, data, p, g, width=width, mode='age-tile')
                       for name, data, p, g in cases if name.startswith('roles/')}
            total = summarize(records)
        p, d = total['prompt'], total['decode']
        results.append(dict(width=width, prompt_stream_floor=p['stream_floor'],
                            prompt_boundaries=p['route'] + p['select'] + p['finish'],
                            **{k: p[k] + d[k] for k in COUNTERS}))
    return results


def control_rows(n):
    # All 256 experts per layer over 32 rows, no duplicates within a row.
    return b''.join(bytes(range(t * 8, t * 8 + 8)) * 40 for t in range(n))


def controls(binary):
    data = control_rows(8)
    expected = {'work-alias': 'stale work', 'read-alias': 'stale route',
                'input-alias': 'stale input',
                'reversed': 'state update order', 'future-kv': 'noncausal index',
                'age32': 'prefill cache', 'expired': 'stale expert', 'retained': 'retained tile'}
    return {mode: run(binary, data, 8, width=8, first=2051, mode=mode, reject=why)
            for mode, why in expected.items()}


def provenance():
    inputs = [DATA / f for f in ('coding.jsonl', 'review.jsonl', 'roles/replay.json',
                                 'roles/prefix.jsonl', 'fork-audit/readback.json')]
    inputs += [DATA / 'roles' / (role + '.jsonl') for role in ROLES]
    sources = [ROOT / s for s in SOURCES]
    sources += [HERE / 'tag_cache.h', HERE / 'review.py', ROOT / 'engines/common/stream.c',
                ROOT / 'engines/common/engine.h', ROOT / 'engines/common/engine_internal.h',
                ROOT / 'device/bonaire_device.h']
    sources += [ROOT / 'engines/loyal' / f for f in
                ('cache.c', 'cache.h', 'index.h', 'readers.h', 'bonaire/graph.h',
                 'bonaire/manifest.h', 'bonaire/layout.h', 'bonaire/arena.c', 'bonaire/arena.h',
                 'bonaire/bindings.c', 'bonaire/bindings.h', 'bonaire/executor.c',
                 'bonaire/host.c', 'bonaire/buffer_ranges.h')]
    sources += [ROOT / 'kernels' / f for f in
                ('loyal/pups.cl', 'loyal-graph/projection.cl', 'loyal-router/router.cl',
                 'loyal-fused/fused.cl', 'loyal-graph-state/state.cl', 'loyal-graph-index/index.cl')]
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(inputs + sources)}


def replay(binary):
    prior = json.loads((DATA / 'fork-audit/readback.json').read_text())['3400']
    cases = list(fixtures())
    if any(len(d) != 320 * (p + g) for _, d, p, g in cases):
        raise ValueError('trace extent')
    trials = {}
    for mode in ('lru', 'age-tile', 'age-ramp'):
        for width in ((32,) if mode == 'age-ramp' else WIDTHS):
            records = {}
            for name, data, p, g in cases:
                result = run(binary, data, p, g, width=width, mode=mode)
                if width == 1:
                    compare_prior(result, prior, name, mode)
                records[name] = result
            trials[f'{mode}/{width}'] = dict(four_roles=summarize(records), jobs=records)
    synthetic = {}
    for first, n in ((2048, 8), (16352, 32)):
        for width in (1, 32):
            synthetic[f'{first}/{width}'] = run(binary, control_rows(n), n, width=width,
                                                 first=first, mode='age-tile')
    return dict(scope='CPU graph and identity tags only. No weights, GPU, PM4, time or admission.',
                console_qualified=False, slot_bytes=850688, stream_cap_calls=62,
                source_and_input_sha256=provenance(), width_one_prior_match=True,
                rejected=controls(binary), synthetic_zero_key_windows=synthetic,
                age_tile_four_roles_sweep=sweep(binary, trials, cases), trials=trials)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as work:
        exe = Path(work) / 'schedule'
        build(exe)
        print(json.dumps(replay(exe), indent=2))
