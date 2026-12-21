# SPDX-License-Identifier: GPL-3.0-only
"""Exercise the attended observer on synthetic Linux 6.15 NFSv3 snapshots."""
import contextlib
import io
import json
import unittest
from unittest.mock import patch

from qualification.pups_probe import observe


def fixture(t=0):
    options = 'rw,vers=3,rsize=4096,wsize=4096,hard,proto=tcp'
    calls = ('NULL GETATTR SETATTR LOOKUP ACCESS READLINK READ WRITE CREATE MKDIR SYMLINK MKNOD '
             'REMOVE RMDIR RENAME LINK READDIR READDIRPLUS FSSTAT FSINFO PATHCONF COMMIT').split()
    ops = {name: '0 0 0 0 0 0 0 0 0' for name in calls}
    ops['READ'] = (f'{12+2*t} {12+3*t} {t} 120 {50000+8300*t} {2+t} '
                   f'{10+t*3} {15+t*5} {t}')
    ops['GETATTR'] = f'{1+t} {1+t} 0 100 80 0 0 0 0'
    stats = ['device nas:/private mounted on / with fstype nfs statvers=1.1',
             '\topts:\t'+options, f'\tbytes:\t1 2 3 4 {49152+8192*t} 6 7 8',
             '\tRPC iostats version: 1.1  p/v: 100003/3 (nfs)', '\tper-op statistics',
             *[f'\t{name:>12}: {value}' for name, value in ops.items()], '',
             'device nas:/other mounted on /mnt/data with fstype nfs statvers=1.1',
             '\topts:\t'+options, 'READ: 1300 1300 0 0 0 0 0 0 0']

    def softnet(cpu, n):
        return ' '.join(f'{x:08x}' for x in [220+n*12, n, 6+n*18, *([0]*9), cpu, 0, 0])

    # CPUs 0 and 2 online. Reverse softnet order to catch accidental row indexing.
    return {
        'sys/kernel/random/boot_id': ['eeeeeeee-ffff-0000-1111-222222222222'],
        'meminfo': ['MemTotal: 5999999 kB', f'MemAvailable: {5600000-10*t} kB'],
        'vmstat': ['pswpin 0', f'pswpout {3*t}', f'oom_kill {t}', f'pgmajfault {100+5*t}'],
        'self/mountinfo': [f'27 1 0:20 / / rw,noatime shared:2 - nfs nas:/private {options}',
                           f'29 1 0:24 / /mnt/data ro - nfs nas:/other {options}'],
        'self/mountstats': stats,
        'net/dev': [' eth01: 42 100 0 0 0 0 0 0 0 0 0 0 0 0 0 0',
                    f' eth0: {200+240*t} {7+t} 0 {t} 0 0 0 0 {5+90*t} 4 0 0 0 0 0 0'],
        'interrupts': [' CPU0 CPU2', f' 23: 0 {300+4000*t} PCI-MSI 0-edge eth0',
                       ' 24: 0 100 PCI-MSI 0-edge eth01'],
        'softirqs': [' CPU0 CPU2', f' NET_RX: 2 {10+19*t}'],
        'net/softnet_stat': [softnet(2, t), softnet(0, 0)],
        'stat': ['cpu  1 2 3 4 5 6 7 8 9 10', f'cpu0 50 0 50 {200+100*t} 0 0 0 0 0 0',
                 f'cpu2 20 0 30 {100+3*t} 0 0 {50+97*t} 0 {5+20*t} 0'],
    }


def sample(t=0, data=None):
    if data is None:
        data = fixture(t)
    with patch.object(observe.time, 'monotonic_ns', side_effect=[10**9*t, 10**9*t+999]):
        return observe.snapshot('eth0', data.__getitem__)


class ObserverTest(unittest.TestCase):
    def test_idle_traffic_and_softirq_are_separate(self):
        row = observe.report(1, sample(0), sample(1))
        self.assertEqual(row['elapsed_ns'], 10**9)
        self.assertEqual(row['collection_ns'], 999)
        self.assertEqual(row['irq_count'], 4000)
        self.assertEqual((row['rx_bytes'], row['rx_packets'], row['tx_bytes']), (240, 1, 90))
        self.assertEqual(row['cpus'][2], dict(irq_count=4000, net_rx=19, processed=12,
                                             dropped=1, time_squeeze=18, ticks=100,
                                             softirq_ticks=97, softirq_pct=97.0))
        self.assertEqual(row['cpus'][0]['time_squeeze'], 0)
        self.assertEqual(row['mem_available_kib'], 5599990)
        self.assertEqual((row['pswpout'], row['oom_kill'], row['pgmajfault']), (3, 1, 5))

    def test_root_rpc_metrics_and_non_read_calls(self):
        row = observe.report(1, sample(0), sample(1))
        self.assertEqual(row['nfs_rsize'], 4096)
        self.assertEqual(row['nfs_mount_id'], 27)
        self.assertEqual(row['nfs_calls'], 3)
        self.assertEqual(row['nfs_server_read_bytes'], 8192)
        keys = 'ops extra_transmissions timeouts reply_bytes queue_ms rtt_ms execute_ms errors'
        self.assertEqual([row['nfs_read_'+k] for k in keys.split()], [2, 1, 1, 8300, 1, 3, 5, 1])
        self.assertNotIn('private', json.dumps(row))

    def test_missing_ambiguous_or_damaged_input(self):
        for name, change in (
                ('net/dev', lambda x: x[:-1]),
                ('interrupts', lambda x: x+[x[1]]),
                ('softirqs', lambda x: x[:1]),
                ('net/softnet_stat', lambda x: x+x),
                ('net/softnet_stat', lambda x: ['abcd']+x[1:]),
                ('stat', lambda x: x[:2]),
                ('meminfo', lambda x: ['MemAvailable: 99999']),
                ('vmstat', lambda x: x[1:]),
                ('self/mountinfo', lambda x: x+x),
                ('self/mountinfo', lambda x: [s.replace('vers=3', 'vers=4.2') for s in x]),
                ('self/mountstats', lambda x: x+x),
                ('self/mountstats', lambda x: [s.replace('4096', '65536') for s in x]),
                ('self/mountstats', lambda x: [s for s in x if 'COMMIT:' not in s]),
                ('self/mountstats', lambda x: [s.replace('nas:/private', 'nas:/other') for s in x])):
            with self.subTest(name=name), self.assertRaises((ValueError, KeyError)):
                data = fixture()
                data[name] = change(data[name])
                sample(data=data)

    def test_never_bridge_identity_changes_or_counter_resets(self):
        for name, old, new in (('sys/kernel/random/boot_id', 'eeee', 'aaaa'),
                               ('self/mountinfo', '27 ', '23 '), ('interrupts', '23:', '24:'),
                               ('net/softnet_stat', '000000e8', '00000000'),
                               ('vmstat', 'pgmajfault 105', 'pgmajfault 0')):
            with self.subTest(name=name), self.assertRaises(ValueError):
                data = fixture(1)
                data[name] = [x.replace(old, new) for x in data[name]]
                observe.report(1, sample(0), sample(1, data))
        with self.assertRaises(ValueError):
            observe.report(1, sample(0), sample(0))

    def test_cli_writes_jsonl_and_preserves_partial_failure(self):
        for error in (False, True):
            with self.subTest(error=error):
                rows = [sample(0), sample(1), OSError('fixture') if error else sample(2)]
                out, err = io.StringIO(), io.StringIO()
                with (patch.object(observe, 'snapshot', side_effect=rows),
                      patch.object(observe.time, 'sleep') as sleep,
                      contextlib.redirect_stdout(out), contextlib.redirect_stderr(err)):
                    self.assertEqual(observe.main(['eth0', '2']), int(error))
                self.assertEqual(sleep.call_count, 2)
                self.assertEqual(bool(err.getvalue()), error)
                lines = [json.loads(x) for x in out.getvalue().splitlines()]
                self.assertEqual([x['seq'] for x in lines], list(range(3-int(error))))
                self.assertEqual(lines[0]['kind'], 'baseline')
                self.assertEqual(lines[1]['kind'], 'interval')
                self.assertEqual(lines[0]['nfs_read_ops'], 12)
                self.assertEqual(lines[1]['nfs_read_ops'], 2)
                self.assertNotIn('private', out.getvalue())

    def test_argument_bounds(self):
        with patch.object(observe, 'snapshot') as read, contextlib.redirect_stderr(io.StringIO()):
            for args in ([], ['eth0', '-1'], ['eth0', '0'], ['eth0', '3601'], ['../eth0', '1']):
                self.assertEqual(observe.main(args), 2)
            read.assert_not_called()
