# SPDX-License-Identifier: GPL-3.0-only
import contextlib
import io
from pathlib import Path
import tempfile
import unittest

from qualification.pups_check import idle

BOOT = 'eeeeeeee-ffff-0000-1111-222222222222'


class IdleCheck(unittest.TestCase):
    def setUp(self):
        path = tempfile.TemporaryDirectory()
        self.addCleanup(path.cleanup)
        self.root=Path(path.name)
        for k,v in {'status':'0\n','stderr':'','boot_id':BOOT+'\n',
                    'lease':f'BNRLEASE1 {BOOT} 301000000001 4 64 0\n'}.items():
            (self.root/k).write_text(v)
        self.rows=[f'{i*idle.SECOND},65.000,67.000,0,5905580032,0,0,0,80.000' for i in range(1,302)]
        self.check(self.rows)

    def check(self,rows):
        (self.root/'telemetry.csv').write_text('\n'.join([idle.HEADER,*rows,'']))
        return idle.inspect(self.root)

    def at_times(self, times, lag=1):
        (self.root/'lease').write_text(f'BNRLEASE1 {BOOT} {times[-1]+lag} 4 64 0\n')
        return [f"{t},{row.split(',',1)[1]}" for t,row in zip(times,self.rows,strict=True)]

    def test_idle_only(self):
        result=self.check(self.rows)
        self.assertEqual(result['constant_sensors'],[True,True])
        self.assertEqual(result['span_ns'],300*idle.SECOND)
        self.assertEqual(result['longest_warm_span_ns'],0)
        self.assertEqual(result['revocation_lag_ns'],1)
        self.assertFalse(result['revocation_over_lease_age'])
        self.assertEqual(result['gaps_over_lease_age_after_samples'],[])
        self.assertFalse(result['console_qualified'] or result['admission_checked'] or result['starts_work'])

    def test_hotter_sensor_can_switch_without_resetting_warm_duration(self):
        rows = self.rows.copy()
        for i in range(240,301):
            rows[i] = rows[i].replace('65.000' if i%2 else '67.000', '77.000')
        with self.assertRaisesRegex(ValueError, 'warm replay.*301'):
            self.check(rows)
        rows[240] = self.rows[240].replace('67.000', '76.999')
        self.assertEqual(self.check(rows)['longest_warm_span_ns'], 59*idle.SECOND)
        rows[240] = self.rows[240].replace('67.000', '81.999')
        rows[270] = self.rows[270]
        self.assertEqual(self.check(rows)['longest_warm_span_ns'], 29*idle.SECOND)

    def test_warm_replay_uses_elapsed_time(self):
        ticks = [i*idle.SECOND for i in range(1,302)]
        ticks[-1] += 59*idle.SECOND
        rows = self.at_times(ticks)
        for i in (-2,-1):
            rows[i] = rows[i].replace('65.000','78.000')
        with self.assertRaisesRegex(ValueError,'warm replay'):
            self.check(rows)

    def test_rise_rule_only_after_600_seconds_and_strictly_over_one(self):
        ticks = [(1+2*i)*idle.SECOND for i in range(301)]
        rows = self.at_times(ticks)
        rows[-1] = rows[-1].replace('65.000','68.000')
        self.check(rows)
        rows[-1] = rows[-1].replace('68.000','68.001')
        with self.assertRaisesRegex(ValueError,'rise replay.*301'):
            self.check(rows)
        ticks[-1] -= 1
        rows = self.at_times(ticks)
        rows[-1] = rows[-1].replace('65.000','70.000')
        self.check(rows)

    def test_rise_replay_uses_latest_observation_at_least_a_minute_old(self):
        ticks = [(1+2*i)*idle.SECOND for i in range(301)]
        ticks[270] += idle.SECOND  # 59 s old. The eligible previous row is 62 s old.
        rows = self.at_times(ticks)
        rows[270] = rows[270].replace('67.000','66.000')
        rows[-1] = rows[-1].replace('65.000','68.020')
        self.check(rows)
        rows[-1] = rows[-1].replace('68.020','68.040')
        with self.assertRaisesRegex(ValueError,'rise replay'):
            self.check(rows)

    def test_gap_and_revocation_diagnostics_are_not_h1_time_limits(self):
        age = 5*idle.SECOND
        ticks = [i*idle.SECOND for i in range(1,302)]
        ticks[200:] = [t+age-idle.SECOND for t in ticks[200:]]
        result = self.check(self.at_times(ticks,age))
        self.assertEqual(result['max_gap_ns'],age)
        self.assertEqual(result['max_gap_after_sample'],200)
        self.assertEqual(result['excess_over_nominal_ns'],age-idle.SECOND)
        self.assertFalse(result['gaps_over_lease_age_after_samples'])
        self.assertFalse(result['revocation_over_lease_age'])
        ticks[-1] += age-idle.SECOND+1
        result = self.check(self.at_times(ticks,age+1))
        self.assertEqual(result['max_gap_after_sample'],300)
        self.assertEqual(result['gaps_over_lease_age_after_samples'],[300])
        self.assertTrue(result['revocation_over_lease_age'])
        self.assertEqual(result['revocation_lag_ns'],age+1)
        self.assertFalse(result['admission_checked'])

    def test_missing_early_late_or_hot(self):
        for rows in [self.rows[1:], self.rows+[self.rows[-1]], self.rows[::-1],
                     self.rows[:200]+self.rows[199:200]+self.rows[201:]]:
            with self.assertRaises(ValueError):
                self.check(rows)
        for a,b in [('65.000','72.000'),('67.000','82.000'),('65.000','nan'),('67.000',''),
                    ('80.000','79.999'),('5905580032','-1'),('67.000,0','67.000,1')]:
            with self.assertRaises(ValueError):
                self.check([self.rows[0].replace(a,b),*self.rows[1:]])

    def test_revocation(self):
        path=self.root/'lease'
        text=path.read_text()
        for a,b in [(BOOT,'1234-abcd'),('301000000001','300000000000'),(' 4 ',' 0 '),('\n','')]:
            path.write_text(text.replace(a,b))
            with self.assertRaises(ValueError):
                idle.inspect(self.root)

    def test_failure_status_first(self):
        (self.root/'status').write_text('40\n')
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(idle.main([str(self.root)]),40)
