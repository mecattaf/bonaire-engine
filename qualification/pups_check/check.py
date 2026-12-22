# SPDX-License-Identifier: GPL-3.0-only
"""Compare one saved December 21 preview receipt offline. Never launch or admit work."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import sys

BASE = Path(__file__).resolve().parents[1]
NATIVE = BASE / 'evidence/2026-12-21/loyal/native'
MANIFESTS = {
    'SHA256SUMS': 'ff1eebd847cb1e25dd05f9d105a56f38b77462e9d5ea6e0c60a00c85461db341',
    'MODEL.sha256': '0525d3df55a5a22ee9f68cfd6a8df0be597e1aa1096bbb6dce44da3f868c1a11',
}
# Requests, records, logical bytes. Depth one yields one reader batch per record.
STORAGE = {'pages': (96, 768, 3145728), 'bank': (765, 1340, 1139921920)}
# Prompt length, unique experts, Engram bytes, input reads, top IDs and printed logits.
PREDICTIONS = {
    'one': (1, 320, 65536, 1, [4211, 1822, 6093, 11290, 696],
            [15.452563, 13.49055, 13.128324, 12.877264, 12.451505]),
    'coding': (54, 2919, 1867776, 19, [292, 318, 65, 220, 2153],
               [23.20195, 15.854599, 15.411358, 14.567997, 13.784618]),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path, limit=65536):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as f:
        info = os.fstat(fd)
        require(stat.S_ISREG(info.st_mode) and info.st_size <= limit, 'bad file ' + path.name)
        data = f.read(limit + 1)
        require(len(data) == info.st_size, 'size changed ' + path.name)
        return data


def digest(path):
    return hashlib.sha256(read(path, 1024 * 1024)).hexdigest()


def release(trials):
    for name, expected in MANIFESTS.items():
        require(digest(trials / name) == expected, 'wrong preview ' + name)
    manifest = read(NATIVE / 'SHA256SUMS')
    require(hashlib.sha256(manifest).hexdigest() == MANIFESTS['SHA256SUMS'], 'wrong reference')
    hashes = {}
    for line in manifest.decode('ascii').splitlines():
        expected, name = line.split('  ')
        require(digest(trials / name) == expected, 'artifact mismatch ' + name)
        hashes[name] = expected
    return hashes


class FailedStatus(ValueError):
    def __init__(self, name, status):
        super().__init__(f'{name} was {status}')
        self.status = status


def status(folder, name):
    data = read(folder / name, 4)
    require(re.fullmatch(rb'(0|[1-9][0-9]{0,2})\n', data) and int(data) < 256,
            'missing or malformed ' + name)
    if int(data):
        raise FailedStatus(name, int(data))


def unique(pairs):
    row = dict(pairs)
    require(len(pairs) == len(row), 'duplicate JSON key')
    return row


def number(token):
    result = float(token)
    require(math.isfinite(result), 'nonfinite number')
    return result


def records(path, count):
    data = read(path, 8192 * count)
    require(data.endswith(b'\n') and data.count(b'\n') == count, 'wrong line count ' + path.name)
    for line in data[:-1].split(b'\n'):
        require(0 < len(line) <= 8192, 'empty or oversized line')
        row = json.loads(line.decode('ascii'), object_pairs_hook=unique, parse_float=number,
                         parse_constant=number)
        require(isinstance(row, dict), 'expected JSON object')
        yield row


def counter(x):
    return type(x) is int and 0 <= x < (1 << 64)


def fields(row, fixed, counters='', decimals='', nested=''):
    require(isinstance(row, dict) and set(row) == set(fixed) | set(counters.split()) |
            set(decimals.split()) | set(nested.split()), 'unexpected or missing fields')
    for key, value in fixed.items():
        require(type(row[key]) is type(value) and row[key] == value, 'mismatch ' + key)
    for key in counters.split():
        require(counter(row[key]), 'invalid counter ' + key)
    for key in decimals.split():
        require(type(row[key]) is float and 0 <= row[key] < 2**64, 'invalid measurement ' + key)


def storage(stage, row, trace):
    requests, count, size = STORAGE[stage]
    fields(row, dict(kind=stage, backend='posix', mode='random', depth=1, trace_sha256=trace,
                     requests=requests, batches=count, verified_records=count, logical_bytes=size,
                     submitted_bytes=size, reported_memory_alignment=0, reported_offset_alignment=0,
                     console_qualified=False, inference_supported=False),
           'open_ns close_ns fetch_ns verify_copy_ns elapsed_ns p50_position_ns '
           'p95_position_ns max_position_ns', nested='nfs')
    require(0 < row['p50_position_ns'] <= row['p95_position_ns'] <= row['max_position_ns']
            <= row['elapsed_ns'] and row['open_ns'] and row['close_ns'] and row['fetch_ns'] and
            row['verify_copy_ns'] and row['fetch_ns'] + row['verify_copy_ns'] <= row['elapsed_ns'],
            'inconsistent storage timings')
    nfs = row['nfs']
    fields(nfs, dict(profile='nfs-root'),
           'mount_id rsize server_read_bytes read_ops read_replies_bytes')
    require(0 < nfs['mount_id'] < 2**32 and 0 < nfs['rsize'] <= 1048576, 'invalid NFS identity')
    return nfs['rsize']


def prediction(stage, header, row):
    compare_prediction(header, row, PREDICTIONS[stage], 'attended, unqualified', 256, 0)


def compare_prediction(header, row, expected, scope, min_slots, hits):
    length, count, size, reads, ids, logits = expected
    fields(header, dict(scope=scope, context=16384, chunk=64, policy=2,
                        depth=4, direct=False, aio_overlap=False, excluded=False),
           'slots', 'load_ms softirq_pct', 'softirq_cpu')
    cpu = header['softirq_cpu']
    require(min_slots <= header['slots'] <= 4096 and header['load_ms'] > 0 and
            type(cpu) is int and -1 <= cpu < 8 and header['softirq_pct'] <= 100 and
            (cpu != -1 or header['softirq_pct'] == 0), 'invalid Jaguar startup metrics')
    fields(row, dict(positions=length, input_reads=reads, unique_total=count, hits_total=hits,
                     expert_bytes_total=(count-hits)*850688, engram_bytes_total=size, console_qualified=False),
           'peak_kib major_faults minor_faults voluntary involuntary',
           'step_ms blocked_ms_total delta_ms_total attention_ms_total mlp_ms_total head_ms_total',
           'top5 logits')
    require(row['top5'] == ids and all(counter(i) for i in row['top5']), 'wrong top five IDs')
    require(row['logits'] == logits and all(type(x) in (float, int) for x in row['logits']),
            'wrong top five logits')
    require(0 < row['peak_kib'] <= 8 * 1024 * 1024 and row['step_ms'] > 0 and
            row['blocked_ms_total'] <= row['mlp_ms_total'] and
            sum(row[k + '_ms_total'] for k in ('delta', 'attention', 'mlp', 'head'))
            <= row['step_ms'] + 0.003, 'inconsistent model timings or memory')


OBS_COUNTS = ('irq nfs_mount_id nfs_rsize mem_available_kib monotonic_ns collection_ns '
              'rx_bytes rx_packets rx_errors rx_dropped tx_bytes tx_packets tx_errors tx_dropped '
              'irq_count nfs_calls nfs_server_read_bytes nfs_read_ops nfs_read_extra_transmissions '
              'nfs_read_timeouts nfs_read_reply_bytes nfs_read_queue_ms nfs_read_rtt_ms '
              'nfs_read_execute_ms nfs_read_errors pgmajfault pswpin pswpout oom_kill')


def timing(folder, stage, boot, required, min_ns):
    """Optional console CLOCK_MONOTONIC stamps around a single attended command."""
    names = ('begin.jsonl','end.jsonl')
    if not required and not any(os.path.lexists(folder/n) for n in names):
        return None
    bounds = []
    for name in names:
        row, = records(folder/name,1)
        fields(row,dict(boot_id=boot,stage=stage), 'monotonic_ns')
        bounds.append(row['monotonic_ns'])
    require(0 < bounds[0] < bounds[1] and bounds[1]-bounds[0] >= min_ns,
            'trial stamps out of order or shorter than recorded work')
    return bounds


def observer(folder, boot, rsize, intervals, bounds=None, *, samples=None):
    if not any(folder.glob('observer.*')) and intervals is None and bounds is None:
        return 'absent'
    status(folder, 'observer.status')
    require(not read(folder / 'observer.stderr'), 'observer diagnostics')
    script = 'qualification/pups_probe/observe.py'
    expected = f'{digest(BASE.parent / script)}  {script}\n'.encode('ascii')
    require(read(folder / 'observer.sha256') == expected, 'observer digest mismatch')
    count = 30 if intervals is None else intervals
    require(1 <= count <= 3600, 'bad observer interval count')
    for seq, row in enumerate(records(folder / 'observer.jsonl', count+1)):
        fields(row, dict(schema='pups-probe-v1', kind='interval' if seq else 'baseline',
                         seq=seq, boot_id=boot, interface='eth0'),
               OBS_COUNTS + (' elapsed_ns' if seq else ''), nested='cpus')
        cpus = row['cpus']
        require(isinstance(cpus, dict) and cpus and set(cpus) <= set('01234567'), 'bad CPU set')
        for cpu in cpus.values():
            fields(cpu, {}, 'irq_count net_rx processed dropped time_squeeze ticks softirq_ticks',
                   nested='softirq_pct' if seq else '')
            if seq:
                pct = (round(100 * cpu['softirq_ticks']/cpu['ticks'], 2)
                       if 0 < cpu['ticks'] and cpu['softirq_ticks'] <= cpu['ticks'] else None)
                require(type(cpu['softirq_pct']) is type(pct) and cpu['softirq_pct'] == pct,
                        'inconsistent softirq share')
        require(row['irq_count'] == sum(c['irq_count'] for c in cpus.values()) and
                0 < row['nfs_rsize'] <= 1048576 and (rsize is None or row['nfs_rsize'] == rsize)
                and row['nfs_mount_id'] and row['mem_available_kib'] and
                0 < row['collection_ns'] <= row['monotonic_ns'], 'inconsistent observer data')
        identity = row['irq'], row['nfs_mount_id'], row['nfs_rsize'], set(cpus)
        if seq == 0:
            baseline = identity
            start = row['monotonic_ns']
        else:
            require(identity == baseline and row['monotonic_ns'] - previous == row['elapsed_ns']
                    and row['elapsed_ns'] >= 10**9, 'observer changed or missing interval')
            require(not (row['pswpout'] or row['oom_kill']), 'observer swapout or OOM kill')
            require(not (row['nfs_read_errors'] or row['nfs_read_timeouts']), 'review NFS faults')
            require(row['collection_ns'] <= row['elapsed_ns'], 'overlapping observer samples')
        previous = row['monotonic_ns']
        if samples is not None:
            samples.append(row)
    if bounds is not None:
        # The baseline must have finished, and the final sample must only
        # start after the entire trial. A collection spans multiple proc reads.
        require(start <= bounds[0] and bounds[1] <= previous-row['collection_ns'],
                'observer does not bracket the entire trial')
        return 'same boot, observer brackets trial stamps'
    return 'same boot, coverage unverified'


def review(stage, folder, trials, intervals=None, require_coverage=False):
    status(folder, 'status')
    require(not read(folder / 'stderr'), 'trial diagnostics')
    boot = read(folder / 'boot_id', 37).decode('ascii')
    require(re.fullmatch('[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}\n', boot), 'bad boot ID')
    hashes = release(trials)
    storage_stage = stage in STORAGE
    binary = 'loyal-storage-trial' if storage_stage else 'pups-trial'
    trace = hashes['implement.' + stage if storage_stage else stage + '.u32']
    rows = list(records(folder / 'stdout.jsonl', 1 if storage_stage else 2))
    if storage_stage:
        rsize = storage(stage, rows[0], trace)
        min_ns = rows[0]['elapsed_ns']
    else:
        prediction(stage, *rows)
        rsize = None
        # Both phase times are printed to the nearest microsecond.
        min_ns = round(1e6*(rows[0]['load_ms'] + rows[1]['step_ms']))-1000
    bounds = timing(folder,stage,boot[:-1],require_coverage,min_ns)
    observed = observer(folder, boot[:-1], rsize, intervals, bounds)
    return dict(stage=stage, preview_match=True, observer=observed, binary_sha256=hashes[binary],
                input_sha256=trace, admission_checked=False, console_qualified=False,
                inference_supported=False)


def main(args):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('stage', choices=[*STORAGE, *PREDICTIONS])
    parser.add_argument('receipt', type=Path)
    parser.add_argument('--trials', required=True, type=Path)
    parser.add_argument('--intervals', type=int)
    parser.add_argument('--require-coverage', action='store_true',
                        help='require console start/end stamps enclosed by observer samples')
    options = parser.parse_args(args)
    try:
        result = review(options.stage, options.receipt, options.trials, options.intervals,
                        options.require_coverage)
    except (ValueError, RecursionError, OSError) as exc:
        print(f'Stop. {exc}', file=sys.stderr)
        return exc.status if isinstance(exc, FailedStatus) else 1
    print(json.dumps(result))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
