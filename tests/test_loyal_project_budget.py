# SPDX-License-Identifier: GPL-3.0-only
"""Artificial router rows only. No tokenizer, model or job grades."""
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from references.loyal_calibration import project_budget as b


def block(*starts):
    rows = (bytes(range(start,256))+bytes(range(start)) for start in starts)
    return b''.join(rows)*40


class BudgetTests(unittest.TestCase):
    def test_exact_capacity_limit(self):
        for prefix,grouped,extra,slots,remain in [
            (448,False,262,2378,815616),(448,True,558,2014,87552),
            (206,False,220,2430,620032),(206,True,516,2065,742656),
        ]:
            result = b.budget(prefix,grouped)
            self.assertEqual(result['extra_bytes'],extra*b.MIB)
            self.assertEqual(result['maximum_slots'],slots)
            self.assertEqual(result['maximum_unspent_bytes'],remain)
            self.assertEqual(result['matched_unspent_bytes'],remain+(slots-1920)*850688)
            self.assertEqual((3440+extra)*b.MIB+slots*850688+remain,5632*b.MIB)
            self.assertLess(remain,b.r.SLOT)
        with self.assertRaises(ValueError):
            b.budget(512,True)

    def test_quotas_and_release(self):
        # 64 distinct keys suffice to fill all prompt quotas. The second
        # grouped request also touches all these keys after reserve release.
        rows = tuple(bytes(range(i,i+8)) for i in range(0,64,8))
        data = [(phase,layer,rows) for phase in ('prefix','suffix','feedback') for layer in range(40)]
        for slots in (1920,2014,2065,2378,2430):
            x = b.simulate(data,slots)
            self.assertEqual(x['half_life'],slots*1.5/320.)
            self.assertEqual(x['peak_slots'],slots)
            self.assertEqual(x['phase_fills'],dict(prefix=2560,project=0,
                             suffix=2560-slots+256,feedback=2560-slots))
        for slots in (511,4097):
            with self.assertRaises(ValueError):
                b.simulate(data,slots)

    def test_merged_chunks_and_failed_guess(self):
        # No expected answer is present. The grouped suffix sees all four
        # inputs at one barrier and the final two speculative rows are lost.
        head = dict(prefix=206,mode=1)
        records = [dict(project={},cut=273),dict(suffixes={})]
        ranks = block(*([0]*206))+block(*([8]*64))+block(16,16,16)
        ranks += block(*([24]*80))
        for i in range(4):
            records.append(dict(job=i,prompt=293,output=2,blocks=[[3,1,1]]))
            ranks += block(32,40,48)+block(32)
        events = list(b.requests(head,records,ranks))
        self.assertEqual(len(events),40*(1+2+1+4*2))
        self.assertEqual(len(events[3*40][2]),80)
        for slots in (1920,2065):
            out = b.simulate(events,slots)
            self.assertEqual(out['phase_fills']['prefix'],320)
            self.assertEqual(out['phase_fills']['project'],640)
            self.assertEqual(out['phase_fills']['suffix'],320)
            self.assertGreaterEqual(out['phase_fills']['feedback'],960)
        with self.assertRaises(ValueError):
            list(b.requests(head,records,ranks+b'x'))

    def test_replay_binding(self):
        head = dict(prefix=206,mode=0,slots=1920,cap=64,extra=220*b.MIB,console_qualified=False,
                    prefix_expert_bytes=320*b.r.SLOT)
        records = [dict(job=i,prompt=207,output=1,positions=207,blocks=[],proposed_matches=0,
                        rejections=0,decode=dict(expert_bytes=0),
                        prefill=dict(expert_bytes=320*b.r.SLOT if not i else 0)) for i in range(12)]
        ranks = block(*([0]*206))+block(8)*12
        raw = ''.join(json.dumps(r)+'\n' for r in [head,*records]).encode()
        with tempfile.TemporaryDirectory() as tmp:
            j = Path(tmp)/'test.json'
            j.write_text(json.dumps(dict(trial_sha256=sha256(raw).hexdigest(),
                                         raw_ranks_sha256=sha256(ranks).hexdigest())))
            j.with_suffix('.jsonl').write_bytes(raw)
            j.with_suffix('.ranks').write_bytes(ranks)
            prior = b.project_replay.replay(head,records,ranks,False)
            prior['receipt_sha256'] = sha256(j.read_bytes()).hexdigest()
            result = b.study(j,prior,False)
            self.assertEqual(result['matched']['fills'],640)
            self.assertEqual(result['maximum']['slots'],2430)
            for args in [(dict(prior,u32_misses_sha256='0'*64),False),(prior,True)]:
                with self.assertRaises(ValueError):
                    b.study(j,*args)
            j.with_suffix('.ranks').write_bytes(ranks[:-1])
            with self.assertRaises(ValueError):
                b.study(j,prior,False)

    def test_signed_delta_across_two_parts(self):
        def counters(fills):
            return {k:dict(fills=fills,slots=1920) for k in ('matched','maximum')}
        rows = [dict(format=fmt,part=i,serial=counters(8),nested=counters(7+3*i))
                for fmt in ('native','compact') for i in range(2)]
        totals = b.totals(rows)
        self.assertEqual(totals['compact']['maximum']['saved_bytes'],-b.r.SLOT)
        self.assertEqual(totals['native']['matched']['serial']['fills'],16)
        with self.assertRaises(ValueError):
            b.totals(rows[:-1])


if __name__=='__main__':
    unittest.main()
