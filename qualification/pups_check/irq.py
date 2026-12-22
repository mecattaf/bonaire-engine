# SPDX-License-Identifier: GPL-3.0-only
"""Summarize one saved H0 observer window offline. No sampling or admission."""
import argparse
from fractions import Fraction
import json
import os
from pathlib import Path
import re
import sys

if __package__:
    from . import check
else:
    import check


DEVICE = ('rx_bytes', 'rx_packets', 'rx_errors', 'rx_dropped',
          'tx_bytes', 'tx_packets', 'tx_errors', 'tx_dropped', 'irq_count',
          'nfs_calls', 'nfs_read_ops', 'nfs_server_read_bytes')
SOFTNET = ('net_rx', 'processed', 'dropped', 'time_squeeze')
CPU = ('irq_count', *SOFTNET, 'ticks', 'softirq_ticks')


def rates(counts, elapsed_ns):
    return {k: v * 10**9 / elapsed_ns for k, v in counts.items()}


def cpu_summary(rows, elapsed_ns):
    counts = {k: sum(row[k] for row in rows) for k in CPU}
    # These are all-softirq ticks. One unusable observation makes the share
    # uncertain even if summing it with the other intervals hides the problem.
    share = None
    if all(row['softirq_pct'] is not None for row in rows):
        share = round(100 * counts['softirq_ticks'] / counts['ticks'], 2)
    return dict(**counts, softirq_pct=share, per_second=rates(counts, elapsed_ns))


def pair(row):
    # The eth0 counters and system-wide softnet counters have different scopes.
    counts = {k: row[k] for k in DEVICE}
    counts.update({k: sum(cpu[k] for cpu in row['cpus'].values()) for k in SOFTNET})
    return dict(seq=row['seq'], elapsed_ns=row['elapsed_ns'], collection_ns=row['collection_ns'],
                totals=counts, per_second=rates(counts, row['elapsed_ns']), cpus=row['cpus'])


def inspect(folder, intervals):
    check.require(type(intervals) is int and 1 <= intervals <= 3600, 'bad observer interval count')
    check.require(not any(os.path.lexists(folder/name) for name in ('begin.jsonl', 'end.jsonl')),
                  'trial stamps in H0 recording')
    boot = check.read(folder/'boot_id', 37).decode('ascii')
    check.require(re.fullmatch(r'[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}\n', boot), 'bad boot ID')
    samples = []
    check.observer(folder, boot[:-1], None, intervals, samples=samples)
    baseline, *rows = samples
    # Sequence zero is an absolute baseline. All later rows already hold deltas.
    pairs = [pair(row) for row in rows]
    elapsed = sum(row['elapsed_ns'] for row in rows)
    totals = {k: sum(p['totals'][k] for p in pairs) for k in (*DEVICE, *SOFTNET)}
    cpus = {cpu: cpu_summary([row['cpus'][cpu] for row in rows], elapsed)
            for cpu in sorted(baseline['cpus'])}

    # Compare exact rates before formatting. Keep the first interval on a tie.
    peaks = {k: max(pairs, key=lambda p: Fraction(p['totals'][k], p['elapsed_ns']))['seq']
             for k in totals}
    return dict(scope='Saved H0 observer only. Idle state unverified.',
                console_qualified=False, admission_checked=False, starts_work=False,
                interface=baseline['interface'], irq=baseline['irq'],
                nfs_mount_id=baseline['nfs_mount_id'], nfs_rsize=baseline['nfs_rsize'],
                baseline_collection_ns=baseline['collection_ns'], intervals=intervals,
                elapsed_ns=elapsed, totals=totals, per_second=rates(totals, elapsed),
                cpus=cpus, peak_irq_seq=peaks['irq_count'], peak_seq=peaks, pairs=pairs)


def main(args):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--intervals', type=int, required=True)
    opt = parser.parse_args(args)
    try:
        report = inspect(opt.folder, opt.intervals)
    except (ValueError, RecursionError, OSError) as exc:
        print(f'Stop. {exc}', file=sys.stderr)
        return exc.status if isinstance(exc, check.FailedStatus) else 1
    print(json.dumps(report, allow_nan=False))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
