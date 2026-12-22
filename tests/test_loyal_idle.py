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

    def test_idle_only(self):
        result=self.check(self.rows)
        self.assertEqual(result['constant_sensors'],[True,True])
        self.assertEqual(result['span_ns'],300*idle.SECOND)
        self.assertFalse(result['console_qualified'] or result['admission_checked'] or result['starts_work'])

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
