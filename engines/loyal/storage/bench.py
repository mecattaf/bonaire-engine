"""Strix only. One-pass lab matrix using the test-linked binary and synthetic telemetry."""
import argparse
import json
from pathlib import Path
import platform
import subprocess


def counters(mount):
    """Linux NFS per-mount counters. Other readers on the mount may be included."""
    active = False
    data = {}
    for line in Path('/proc/self/mountstats').read_text().splitlines():
        if line.startswith('device '):
            active = f' mounted on {mount} with fstype nfs' in line
        if not active:
            continue
        fields = line.split()
        if fields and fields[0] == 'bytes:':
            data['server_read_bytes'] = int(fields[5])
        if fields and fields[0] in ('READ:', 'READ_PLUS:'):
            data['read_ops'] = data.get('read_ops', 0) + int(fields[1])
            data['read_replies_bytes'] = data.get('read_replies_bytes', 0) + int(fields[5])
    if len(data) != 3:
        raise ValueError('NFS mount counters unavailable')
    return data


def run(args, role, kind, backend, mode, depth, phase):
    trace = args.traces / f'{role}.{kind}'
    expected = args.workload['roles'][role][kind]
    before = counters(args.mount)
    p = subprocess.run([args.binary, args.data / kind, kind, trace, 'mock',
                        backend, mode, str(depth)], check=True, stdout=subprocess.PIPE)
    after = counters(args.mount)
    result = json.loads(p.stdout)
    if (result['trace_sha256'] != expected['trace_sha256'] or
            result['verified_records'] != expected['records'] or
            result['logical_bytes'] != expected['logical_bytes'] or
            result['requests'] != expected['batches']):
        raise ValueError('record count or workload mismatch')
    result.update(role=role, phase=phase, synthetic_lease=True,
                  nfs_mount={k: after[k] - before[k] for k in before})
    print(json.dumps(result, separators=(',', ':')), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('traces', type=Path)
    parser.add_argument('data', type=Path)
    parser.add_argument('workload', type=Path)
    parser.add_argument('mount', type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--overlap-crossover', action='store_true',
                      help='compare POSIX, native AIO and AIO with overlapping checks at depth 4')
    mode.add_argument('--direct-crossover', action='store_true',
                        help='compare POSIX, Linux native AIO and io_uring at equal direct queue depths')
    args = parser.parse_args()
    if platform.node() != 'strix-coordinator' or not args.data.resolve().is_relative_to(args.mount):
        raise SystemExit('requires the Strix lab and NFS test data')
    args.workload = json.loads(args.workload.read_text())
    if args.direct_crossover or args.overlap_crossover:
        backends = ('posix', 'aio', 'aio-overlap' if args.overlap_crossover else 'uring')
        for kind in ('pages', 'bank'):
            for depth, rotation in ((1, 0), (2, 1), (4, 0), (4, 1), (4, 2)):
                if args.overlap_crossover and depth != 4:
                    continue
                for backend in backends[rotation:] + backends[:rotation]:
                    run(args, 'implement', kind, backend, 'direct', depth, f'rotation-{rotation}')
        return
    for kind in ('pages', 'bank'):
        for backend in ('posix', 'uring'):
            for depth in (1, 2, 4):
                run(args, 'implement', kind, backend, 'direct', depth, 'direct')
        # No page-cache manipulation. The first buffered pass may encounter
        # cached data. Inspect actual server read bytes before interpreting it.
        run(args, 'implement', kind, 'posix', 'random', 4, 'first-buffered')
        for backend in ('posix', 'uring'):
            for mode in ('normal', 'random'):
                for depth in (1, 2, 4):
                    run(args, 'implement', kind, backend, mode, depth, 'repeat-buffered')
        for role in ('review', 'test', 'design'):
            run(args, role, kind, 'posix', 'random', 4, 'other-role')


if __name__ == '__main__':
    main()
