# SPDX-License-Identifier: GPL-3.0-only
"""Cross-check the optional native tile owner against the CPU schedule replay."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

from . import review

SOURCE = Path('engines/loyal')
HERE = Path('references/loyal_bonaire_review')
RECEIPT = review.DATA / 'bonaire_review/replay.json'
KEYS = (*review.COUNTERS, 'batch_callbacks', 'checked_slots')


def build(directory, *, flags=()):
    compiler = os.environ.get('BONAIRE_LOYAL_CLANG', os.environ.get('CC', 'cc'))
    common = [compiler, '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror', '-Iengines/loyal',
              *flags, SOURCE / 'readers.c', '-pthread']
    enabled = ['-DLOYAL_AGE_TILE_EXPERIMENT=1']

    def build_and_test(name, source, options):
        exe = directory / name
        subprocess.run([*common, *options, SOURCE / 'cache.c', SOURCE / source, '-o', exe],
                       cwd=review.ROOT, check=True)
        return subprocess.check_output([exe], text=True).strip()

    for name, options in [('default', []), ('enabled', enabled)]:
        build_and_test(name, 'test_cache.c', options)
    msg = build_and_test('full', 'bonaire/test_age_tile.c', enabled)
    if msg != 'full-payload slot and retirement checks passed':
        raise ValueError(msg)
    identity = build_and_test('identity', 'bonaire/test_host_identity.c',
                              ['-Idevice', '-Icommon', '-Iengines/common', '-Iengines/loyal/storage',
                               '-ffunction-sections', '-fdata-sections', '-Wl,--gc-sections'])
    if identity != 'host and cache mapping identity checked':
        raise ValueError(identity)
    graph = ['-Idevice', '-Iengines/common', '-Iengines/loyal/storage', '-ffp-contract=off',
             '-ffunction-sections', '-fdata-sections', '-Wl,--gc-sections', '-lm',
             SOURCE / 'bonaire/executor.c', SOURCE / 'bonaire/graph.c',
             Path('engines/common/engine.c'), SOURCE / 'index.c']
    baseline = build_and_test('executor', 'bonaire/test_executor.c', graph)
    if not baseline.endswith('Pups executor CPU-only retirement and failure checks passed'):
        raise ValueError(baseline)
    details = build_and_test('boundary', 'bonaire/test_age_boundary.c', [*enabled, *graph])
    if not details.endswith('CPU executor, KV and ticket checks passed'):
        raise ValueError(details)
    (directory / 'boundary.txt').write_text(details)
    exe = directory / 'metadata'
    subprocess.run([*common, *enabled, HERE / 'native.c', '-o', exe],
                   cwd=review.ROOT, check=True)
    return exe


def check(exe):
    saved = json.loads(RECEIPT.read_text())
    if saved['source_and_input_sha256'] != review.provenance():
        raise ValueError('rebuild the graph receipt after any source change')
    distinct = subprocess.check_output([exe, '32', '264', '32', '0', '0'],
                                       input=review.control_rows(32))
    if list(map(int, distinct.split())) != [10240, 0, 10240, 1280, 10240]:
        raise ValueError('all 256 experts should fit exactly in the transient pool')
    fixtures = list(review.fixtures())
    matched, slots = {}, 0
    for name, trial in saved['trials'].items():
        policy, size = name.split('/')
        if policy == 'lru' or size == '1':
            continue
        matched[name] = []
        for job, data, p, d in fixtures:
            ref = trial['jobs'][job]
            args = [exe, size, str(ref['gpu_slots']), str(p), str(d), str(int(policy == 'age-ramp'))]
            output = subprocess.check_output(args, input=data).decode()
            actual = [list(map(int, line.split())) for line in output.splitlines()]
            expected = [[ref['prompt'][k] for k in KEYS]]
            if d:
                expected.append([ref['prompt'][k] + ref['decode'][k] for k in KEYS])
            if actual != expected:
                raise ValueError((name, job, actual, expected))
            slots += actual[-1][-1]
            matched[name].append(job)
    files = [review.ROOT / p for p in (SOURCE / 'cache.c', SOURCE / 'cache.h', SOURCE / 'readers.c',
             SOURCE / 'test_cache.c', SOURCE / 'bonaire/age_tile.h', SOURCE / 'bonaire/age_tile.inc',
             SOURCE / 'bonaire/test_age_boundary.c', SOURCE / 'bonaire/test_executor.c',
             SOURCE / 'bonaire/test_host_identity.c',
             SOURCE / 'bonaire/executor.h', SOURCE / 'bonaire/arena.h', SOURCE / 'bonaire/host.h',
             Path('engines/common/stream.h'),
             SOURCE / 'bonaire/test_age_tile.c', HERE / 'native.c', HERE / 'native.py')]
    hashes = {str(p.relative_to(review.ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in [*files, RECEIPT]}
    return dict(scope='CPU-only native cache. Full synthetic slots in unit test, tags in trace replay.',
                console_qualified=False, default_cache_test=True, enabled_cache_test=True,
                full_payload_test=True, host_identity_test=True,
                all_distinct_slots=10240, counters=list(KEYS), matched=matched,
                cpu_executor=(exe.parent / 'boundary.txt').read_text().splitlines(),
                checked_slots=slots, source_and_replay_sha256=hashes)


def verify(flags=()):
    with tempfile.TemporaryDirectory() as work:
        return check(build(Path(work), flags=flags))


if __name__ == '__main__':
    print(json.dumps(verify(), indent=2))
