# SPDX-License-Identifier: GPL-3.0-only
"""Offline H0 observations, including an uneven sampling clock and sparse CPU IDs."""
import contextlib
from copy import deepcopy
import io
import json
from pathlib import Path
import tempfile
import unittest

from qualification.pups_check import check, irq

if __package__:
    from .test_loyal_receipts import BOOT, encode, probe_rows
else:
    from test_loyal_receipts import BOOT, encode, probe_rows


def observations():
    base, first = probe_rows()
    # Absolute historical values must never be treated as interval deltas.
    base.update(irq_count=8000, rx_bytes=7654321, nfs_read_ops=40, nfs_calls=61)
    base['cpus'][2] = dict(base['cpus'][0], irq_count=8000, ticks=600, softirq_ticks=300)
    first.update(elapsed_ns=1_500_000_000, monotonic_ns=2_500_000_000,
                 irq_count=30, rx_bytes=900, rx_packets=5, tx_bytes=120, tx_packets=2,
                 nfs_calls=3, nfs_read_ops=1, nfs_server_read_bytes=4096)
    first['cpus'][0].update(irq_count=26, net_rx=12, processed=15, ticks=3,
                            softirq_ticks=1, softirq_pct=33.33)
    first['cpus'][2] = dict(first['cpus'][0], irq_count=4, net_rx=6, processed=8,
                            dropped=1, time_squeeze=2, ticks=2, softirq_pct=50.0)
    second = deepcopy(first)
    second.update(seq=2, elapsed_ns=2_500_000_000, monotonic_ns=5_000_000_000,
                  collection_ns=700, irq_count=35, rx_bytes=320, rx_packets=2,
                  rx_errors=1, rx_dropped=2, tx_errors=3, tx_dropped=4,
                  nfs_calls=2, nfs_read_ops=2, nfs_server_read_bytes=8192)
    second['cpus'][0].update(irq_count=25, ticks=7, softirq_pct=14.29)
    second['cpus'][2].update(irq_count=10, ticks=3, softirq_pct=33.33)
    return [base, first, second]


class IdleInterrupts(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        script = 'qualification/pups_probe/observe.py'
        self.write('observer.sha256', f'{check.digest(check.BASE.parent/script)}  {script}\n')
        self.write('observer.status', '0\n')
        self.write('observer.stderr', '')
        self.write('boot_id', BOOT + '\n')
        self.write('observer.jsonl', encode(observations()))

    def write(self, name, data):
        (self.folder/name).write_text(data)

    def review(self, rows):
        self.write('observer.jsonl', encode(rows))
        return irq.inspect(self.folder, len(rows)-1)

    def cli(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            status = irq.main([str(self.folder), '--intervals', '2'])
        return status, out.getvalue(), err.getvalue()

    def test_rates_use_actual_time_and_skip_absolute_baseline(self):
        status, out, err = self.cli()
        self.assertEqual((status, err), (0, ''))
        self.assertNotIn(BOOT, out)
        report = json.loads(out)
        self.assertEqual(report, irq.inspect(self.folder, 2))
        for field in ('console_qualified', 'admission_checked', 'starts_work'):
            self.assertIs(report[field], False)
        self.assertEqual((report['interface'], report['irq'], report['nfs_mount_id'],
                          report['nfs_rsize']), ('eth0', 23, 19, 4096))
        self.assertEqual((report['intervals'], report['elapsed_ns']), (2, 4_000_000_000))
        expected = dict(irq_count=65, rx_bytes=1220, rx_packets=7, tx_bytes=240, tx_packets=4,
                        rx_errors=1, rx_dropped=2, tx_errors=3, tx_dropped=4, nfs_calls=5,
                        nfs_read_ops=3, nfs_server_read_bytes=12288, net_rx=36, processed=46,
                        dropped=2, time_squeeze=4)
        for key, value in expected.items():
            self.assertEqual(report['totals'][key], value, key)
            self.assertAlmostEqual(report['per_second'][key], value/4, msg=key)
        first, second = report['pairs']
        self.assertEqual((first['seq'], second['seq'], second['collection_ns']), (1, 2, 700))
        self.assertEqual((first['elapsed_ns'], second['elapsed_ns']), (1_500_000_000, 2_500_000_000))
        self.assertEqual((first['per_second']['irq_count'], second['per_second']['irq_count']),
                         (20, 14))
        self.assertEqual(first['totals']['net_rx'], 18)
        self.assertEqual(first['cpus']['0']['softirq_pct'], 33.33)
        self.assertEqual(second['cpus']['2']['irq_count'], 10)
        self.assertAlmostEqual(first['per_second']['rx_packets'], 5/1.5)
        self.assertEqual(report['peak_irq_seq'], 1)  # second has more IRQs but a lower rate
        self.assertEqual(report['peak_seq']['rx_bytes'], 1)
        self.assertEqual(report['peak_seq']['nfs_read_ops'], 2)
        self.assertEqual(set(report['cpus']), {'0', '2'})
        cpu = report['cpus']['0']
        self.assertEqual((cpu['ticks'], cpu['softirq_ticks'], cpu['softirq_pct']), (10, 2, 20.0))
        self.assertEqual(cpu['per_second']['irq_count'], 51/4)
        self.assertEqual(report['cpus']['2']['softirq_pct'], 40.0)

    def test_peak_rate_tie_and_later_peak(self):
        rows = observations()
        for count, peak in ((50, 1), (51, 2)):
            rows[2]['irq_count'] = count
            rows[2]['cpus'][2]['irq_count'] = count-25
            self.assertEqual(self.review(rows)['peak_irq_seq'], peak)
        # A floating-point comparison would collapse these two rates into a tie.
        rows[1]['rx_bytes'] = 3 * 2**54
        rows[2]['rx_bytes'] = 5 * 2**54 + 1
        self.assertEqual(self.review(rows)['peak_seq']['rx_bytes'], 2)

    def test_missing_share_is_local_and_never_averaged_away(self):
        for ticks, soft in ((0, 0), (1, 2)):
            with self.subTest(ticks=ticks):
                rows = observations()
                rows[1]['cpus'][0].update(ticks=ticks, softirq_ticks=soft, softirq_pct=None)
                cpus = self.review(rows)['cpus']
                self.assertIsNone(cpus['0']['softirq_pct'])
                self.assertEqual(cpus['2']['softirq_pct'], 40.0)
                self.assertEqual(cpus['0']['softirq_ticks'], soft+1)

    def test_no_traffic_or_ticks(self):
        result = self.review(probe_rows())
        self.assertEqual(result['per_second']['irq_count'], 0)
        self.assertEqual(result['totals']['rx_packets'], 0)
        self.assertIsNone(result['cpus']['0']['softirq_pct'])

    def test_refuse_trial_stamps_and_wrong_interval_counts(self):
        for count in (0, 1, 3, 3601, True, 2.0, None):
            with self.subTest(count=count), self.assertRaises(ValueError):
                irq.inspect(self.folder, count)
        for name in ('begin.jsonl', 'end.jsonl'):
            self.write(name, '{}\n')
            with self.subTest(stamp=name), self.assertRaises(ValueError):
                irq.inspect(self.folder, 2)
            (self.folder/name).unlink()

    def test_inherit_observer_fault_and_continuity_checks(self):
        for key, value in (('irq', 24), ('irq_count', 34), ('interface', 'eth1'),
                           ('nfs_mount_id', 100), ('nfs_rsize', 65536), ('seq', 3),
                           ('elapsed_ns', 2_500_000_001), ('collection_ns', 3_000_000_000),
                           ('pswpout', 1), ('oom_kill', 1), ('nfs_read_errors', 1),
                           ('nfs_read_timeouts', 1)):
            rows = observations()
            rows[2][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.review(rows)
        rows = observations()
        rows[1]['cpus'][0]['softirq_pct'] = 33.34
        with self.assertRaises(ValueError):
            self.review(rows)

    def test_cli_fails_without_partial_report(self):
        for name, value, code in (('observer.status', '40\n', 40),
                                  ('observer.stderr', 'interrupted\n', 1),
                                  ('observer.sha256', 'wrong\n', 1),
                                  ('boot_id', BOOT, 1),
                                  ('boot_id', '0'+BOOT[1:]+'\n', 1),
                                  ('boot_id', None, 1)):
            with self.subTest(name=name, code=code):
                path = self.folder/name
                before = path.read_bytes()
                if value is None:
                    path.unlink()
                else:
                    self.write(name, value)
                status, out, err = self.cli()
                self.assertEqual((status, out), (code, ''))
                self.assertTrue(err)
                path.write_bytes(before)
