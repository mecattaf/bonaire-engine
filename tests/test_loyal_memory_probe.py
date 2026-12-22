# SPDX-License-Identifier: GPL-3.0-only
import contextlib
import errno
import io
import json
import unittest
from unittest.mock import patch

from qualification.pups_probe import memory as vm


TARGET = (17, 2222, 8888)


def stat(t, pid=17, state='R', start=2222):
    # Number each Linux field, including distinct child fault and CPU counters.
    fields = [state, *map(str, range(4, 25))]
    for number, value in [(10, 104 + 7*t), (12, 4 + t), (14, 8 + 4*t), (15, 70 + 3*t),
                          (22, start), (23, 1 << 30), (24, 7000 - t)]:
        fields[number-3] = str(value)
    return f'{pid} (private) R 11\nother name) ' + ' '.join(fields) + '\n'


def sample(t=0, target=TARGET, ns=lambda pid: 8888, **edits):
    data = {
        'sys/kernel/random/boot_id': 'eeeeeeee-ffff-0000-1111-222222222222\n',
        'meminfo': f'MemAvailable: {50000-100*t} kB\nAnonHugePages: {4096+2048*t} kB\n',
        'vmstat': (f'nr_free_pages {900-t}\npgscan_direct {10+4*t}\npgsteal_direct {7+2*t}\n'
                   f'workingset_refault_file {93+20*t}\nthp_fault_fallback {13+t}\n'
                   f'pgmajfault {432+t}\noom_kill 0\n'),
        '17/stat': stat(t),
        '17/smaps_rollup': ('a000-b000 ---p 00000000 00:00 0 [rollup]\n'
                            f'Rss: {30000-2*t} kB\nAnonHugePages: {4096-2048*t} kB\n'),
        **edits,
    }

    def read(path):
        value = data[path]
        if isinstance(value, OSError):
            raise value
        if isinstance(value, list):
            value = value.pop(0)
        if isinstance(value, OSError):
            raise value
        return value

    with patch.object(vm.time, 'monotonic_ns', side_effect=[10**9*t, 10**9*t+500]):
        return vm.snapshot(target, read, ns)


class MemoryProbe(unittest.TestCase):
    def test_scopes_and_signed_gauges(self):
        old, new = sample(0), sample(1)
        baseline = vm.report(0, None, old)
        row = vm.report(1, old, new)
        self.assertEqual(row['elapsed_ns'], 10**9)
        self.assertEqual(row['collection_ns'], 500)
        self.assertEqual(baseline['events']['pgscan_direct'], 10)
        self.assertEqual(row['events']['pgscan_direct'], 4)
        self.assertEqual(row['events']['pgsteal_direct'], 2)
        self.assertEqual(row['events']['thp_fault_fallback'], 1)
        self.assertEqual(row['events']['workingset_refault_file'], 20)
        self.assertEqual(row['events']['oom_kill'], 0)
        self.assertIsNone(row['events']['pswpout'])
        self.assertEqual(row['meminfo_change_kib']['MemAvailable'], -100)
        self.assertEqual(row['meminfo_change_kib']['AnonHugePages'], 2048)
        p = row['process']
        self.assertEqual(p['rollup_change_kib']['AnonHugePages'], -2048)
        self.assertEqual(p['rollup_kib']['Rss'], 29998)
        self.assertEqual(p['stat'], dict(minflt=7, majflt=1, utime_ticks=4, stime_ticks=3))
        self.assertEqual(new['process']['stat']['minflt'], 111)
        self.assertEqual((p['rss_pages'], p['vsize_bytes']), (6999, 1 << 30))
        self.assertNotIn('private', json.dumps(row))
        self.assertNotIn('a000', json.dumps(row))

    def test_missing_is_never_zero_or_a_spanning_delta(self):
        for code, status in [(errno.EACCES, 'denied'), (errno.EPERM, 'denied'), (errno.ENOENT, 'missing')]:
            mid = sample(1, **{'17/smaps_rollup': OSError(code, 'private'), 'vmstat': 'pgmajfault 433\n'})
            self.assertEqual(mid['process']['smaps_rollup'], status)
            for row in [vm.report(1, sample(0), mid), vm.report(2, mid, sample(2))]:
                self.assertIsNone(row['events']['pgscan_direct'])
                self.assertIsNone(row['process']['rollup_change_kib']['Rss'])
                self.assertEqual(row['process']['stat']['majflt'], 1)
        global_only = sample(0, target=None, ns=lambda pid: self.fail('unexpected PID lookup'))
        self.assertIsNone(global_only['process'])

    def test_reject_ambiguous_malformed_or_changed_sources(self):
        for change in (
                {'meminfo': 'MemAvailable: 65000 B'},
                {'vmstat': 'pgscan_direct 1\npgscan_direct 1'},
                {'vmstat': 'pgscan_direct -1'},
                {'17/stat': stat(0, pid=18)},
                {'17/stat': stat(0, state='Z')},
                {'17/stat': [stat(0), stat(0, start=2223)]},
                {'17/smaps_rollup': 'AnonHugePages: 0 kB'},
                {'17/smaps_rollup': OSError(errno.EIO, 'read')},
                {'17/smaps_rollup': FileNotFoundError(errno.ENOENT, 'missing'),
                 '17/stat': [stat(0), FileNotFoundError(errno.ENOENT, 'gone')]}):
            with self.subTest(change=change), self.assertRaises((ValueError, OSError)):
                sample(**change)
        with self.assertRaises(ValueError):
            sample(ns=lambda pid: 8888 if pid == 17 else 8889)
        with self.assertRaises(ValueError):
            sample(ns=lambda pid: 8888 if pid == 'self' else 8889)

    def test_never_bridge_identity_or_counter_changes(self):
        base = sample()
        for row in (sample(), sample(1, target=None), sample(1, vmstat='pgmajfault 1'),
                    sample(1, **{'17/stat': stat(-1)}), dict(sample(1), boot_id='other'),
                    dict(sample(1), process=dict(sample(1)['process'], pidns_inode=9999))):
            with self.subTest(row=row), self.assertRaises(ValueError):
                vm.report(1, base, row)

    def test_cli_partial_failure_and_bounds(self):
        out, err = io.StringIO(), io.StringIO()
        with (patch.object(vm, 'snapshot', side_effect=[sample(), sample(1), OSError('gone')]) as observe,
              patch.object(vm.time, 'sleep'), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err)):
            self.assertEqual(vm.main(['2', '17', '2222', '8888']), 1)
            observe.assert_called_with(TARGET)
        self.assertIn('stopped', err.getvalue())
        rows = list(map(json.loads, out.getvalue().splitlines()))
        self.assertEqual([r['kind'] for r in rows], ['baseline', 'interval'])
        with patch.object(vm, 'snapshot') as observe, contextlib.redirect_stderr(io.StringIO()):
            for args in ([], ['0'], ['3601'], ['1', '17'], ['1', '17', '2'],
                         ['1', '../17', '2', '3'], ['1', '17', '2', '-1']):
                self.assertEqual(vm.main(args), 2)
            observe.assert_not_called()
