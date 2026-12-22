# SPDX-License-Identifier: GPL-3.0-only
"""Hand-built full rank permutations. No source model or captured conversation."""
import hashlib
import struct
import unittest

from references.loyal_calibration import project_replay as p


def row(start):
    return bytes(range(start,256))+bytes(range(start))


def ranks(*starts):
    return b''.join(map(row,starts))*40


def ids(start,end):
    return b''.join(struct.pack('<I',256*layer+i) for layer in range(40) for i in range(start,end))


def fixture(grouped):
    # All four suffixes hit the records from the project header. The
    # rejected third feedback position contributes 320 real cold fills.
    step = 320*p.r.SLOT
    head = dict(prefix=1,slots=1920,cap=64,mode=1,console_qualified=False,
                prefix_expert_bytes=step)
    records = []
    raw = bytearray(ranks(0))
    for start in range(0,12,4):
        if grouped:
            records.extend([dict(start=start,cut=2,project=dict(expert_bytes=step if start==0 else 0)),
                            dict(start=start,count=4,suffixes=dict(expert_bytes=0))])
            raw.extend(ranks(8)+ranks(8,8,8,8))
        for i in range(start,start+4):
            job = dict(job=i,prompt=3,output=3,positions=5,blocks=[[3,2,2]],rejections=1,
                       proposed_matches=1,decode=dict(expert_bytes=2*step if i==0 else 0))
            if not grouped:
                job['prefill'] = dict(expert_bytes=step if i==0 else 0)
                raw.extend(ranks(8,8))
            raw.extend(ranks(16,16,24)+ranks(16,16))
            records.append(job)
    if grouped:
        digest = hashlib.sha256(ids(0,8)+ids(8,16)+ids(16,32)).hexdigest()
        records.append(dict(misses_sha256=digest))
    return head,records,raw


class ProjectReplayTests(unittest.TestCase):
    def test_rejected_inputs_and_replayed_work(self):
        for grouped in (False,True):
            result = p.replay(*fixture(grouped),grouped)
            self.assertEqual(result['fills'],1280)
            self.assertEqual(result['prefix_fills'],320)
            self.assertEqual(result['native_order_checked'],grouped)
            first,second,third = result['groups']
            self.assertEqual([g['fills'] for g in result['groups']],[960,0,0])
            self.assertEqual(first['u32_misses_sha256'],hashlib.sha256(ids(8,16)+ids(16,32)).hexdigest())
            self.assertEqual(first['decode'][0],dict(fills=640,executed=5,discarded=1,replayed=2,replay_fills=0))
            self.assertEqual(second['decode'][0]['fills'],0)
            self.assertEqual(third['decode'][-1]['executed'],5)

    def test_tampering(self):
        for tamper in ('order','bytes','replayed','discarded','rank','extra','mode','matches'):
            with self.subTest(tamper=tamper):
                head,records,raw = fixture(True)
                start = 6*p.r.STEP
                if tamper=='order':
                    records[-1]['misses_sha256'] = hashlib.sha256(ids(8,16)+ids(0,8)+ids(16,32)).hexdigest()
                elif tamper=='bytes':
                    records[0]['project']['expert_bytes'] += p.r.SLOT
                elif tamper=='replayed':
                    raw[start+3*p.r.STEP:start+3*p.r.STEP+256] = row(32)
                elif tamper=='discarded':
                    raw[start+512:start+768] = row(32)
                elif tamper=='rank':
                    raw[0] = raw[1]
                elif tamper=='extra':
                    raw.extend(row(0))
                elif tamper=='mode':
                    head['mode'] = 0
                else:
                    records[2]['proposed_matches'] = 0
                with self.assertRaises(ValueError):
                    p.replay(head,records,raw,True)

    def test_one_trim_across_chunks_then_release(self):
        cache = p.Cache()
        # The earlier chunk touches larger IDs. Read sorting is once per
        # layer, not per chunk. Keep only the most recent prefix records.
        raw = ranks(*([80]*64+list(range(0,64,8))))
        cache.prompt(raw,72,True,True)
        order = b''.join(struct.pack('<I',256*l+i)
                       for l in range(40) for i in [*range(64),*range(80,88)])
        self.assertEqual(cache.misses,order)
        self.assertEqual(cache.peak,1920-256)
        self.assertEqual([len(s) for s in cache.keep],[42]*24+[41]*16)
        cache.prompt(ranks(0,8,16),3)
        self.assertEqual(cache.peak,1920)
        self.assertEqual([len(s) for s in cache.keep],[48]*40)
        # Multiple chronological project chunks trim separately.
        cache = p.Cache()
        cache.prompt(ranks(*([80]*64))+ranks(0),65)
        self.assertEqual(cache.misses,ids(80,88)+ids(0,8))


if __name__=='__main__':
    unittest.main()
