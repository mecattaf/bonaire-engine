# SPDX-License-Identifier: GPL-3.0-only
"""Offline tests for paired GPU receipts. No hardware or model required."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

if __package__:
    from . import paired, test_gpu
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import paired
    import test_gpu


def group(pos, token, second, before, outputs, committed, evaluated, submissions=41):
    visits = before + evaluated
    return dict(position=pos, rows=committed, evaluated=evaluated, input=token, second=second,
                step_ns=100000000, expert_bytes=visits*320*850688, page_bytes=visits*65536,
                gpu_execution=True, console_qualified=False, gpu_ticks=5000000,
                submissions=submissions, hold_ns=0, bank_ns=visits*1000000, hits_host=0,
                hits_gpu=0, gpu_reads=0, gpu_writes=visits*320,
                predictions=[dict(top5=ids, logits=values) for ids, values in outputs])


class PairedReceipt(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.folder = Path(scratch.name)
        self.trace = self.folder/'trace.csv'
        self.mode = 'batch'
        (self.folder/'status').write_text('0\n')
        # Reuse the scalar capacity and calibration fixtures. Pin a tiny
        # synthetic extension here so production hashes remain mandatory.
        source = test_gpu.GPUReceipt()
        source.fixture(3, 1, paired=True)
        setup = source.rows[:-3]
        setup[0].update(host=2019033088, gtt=3524874240, write_only=True,
                        pair_build='tentative', mode='batch')
        setup[6].update(quarters=True, retention=128)
        setup[-1]['elapsed_ns'] = 550_000_000_000
        csv = []
        for r in setup[7:-2]:
            csv.append(f"scalar,{r['position']},{r['kernel']},{r['position']},{r['layer']},{r['groups']}\n")
        for stage, name, size in [('duo', 'u8_pair', 8192), ('tentative', 'conv_probe', 32),
                                  ('commit', 'conv_commit', 32)]:
            csv.append('duo,2,loyal_u8_pair,3,0,8192\n')  # start too late for this trial
            csv.append(f'{stage},0,loyal_{name},1,0,{size}\n')
            setup[-2]['measured_dispatches'] += 1
            setup.insert(-2, dict(setup[7], groups=size, position=1, layer=0,
                                  kernel='loyal_'+name, key=f'{len(setup):064x}'))
        self.trace.write_bytes(''.join(csv).encode())
        pin = hashlib.sha256(self.trace.read_bytes()).hexdigest()
        pins = patch.dict(paired.TRACES, tentative=pin)
        pins.start()
        self.addCleanup(pins.stop)
        tokens, routes, expected = paired.gpu.reference(3)
        (self.folder/'stderr').write_text(''.join(
            'route ' + ' '.join(map(str, [i, *r]))+'\n' for i, r in enumerate(routes)))
        self.rows = setup + [
            group(0, tokens[0], tokens[1], 0, [], 2, 2),
            group(2, tokens[2], paired.NONE, 2, expected, 1, 1),
        ]

    def review(self, suffix=b''):
        (self.folder/'stdout').write_bytes(
            ''.join(json.dumps(r)+'\n' for r in self.rows).encode()+suffix)
        return paired.review(self.folder, 3, 1, 'tentative', self.mode, self.trace)

    def test_batch(self):
        result = self.review()
        self.assertTrue(result['matched_ids_and_route_sets'])
        self.assertEqual(result['prefill_pairs'], 1)
        self.assertEqual(result['calibration_sleep_ns'], 0)
        self.assertFalse(result['console_qualified'])
        self.assertIsNone(result['feedback_tokens_per_second'])
        self.rows[-1]['predictions'][0]['top5'].reverse()
        self.assertFalse(self.review()['matched_ids_and_route_sets'])

    def test_prefix(self):
        self.mode = 'prefix'
        self.rows[0].update(mode='prefix', gtt=3591454720)
        tokens, _, expected = paired.gpu.reference(3)
        marker = dict(stage='prefix', committed=2, save_ns=31, restore_ns=47)
        last = group(2, tokens[-1], paired.NONE, 3, expected, 1, 1)
        self.rows.extend([marker, last])
        result = self.review()
        self.assertTrue(result['matched_ids_and_route_sets'])
        self.assertEqual(result['warm']['expert_bytes'], 320*850688)
        self.assertEqual(result['restore_to_first_ns'], 100000047)
        self.assertTrue(result['replay_logits_match'])
        last['predictions'][0]['logits'][0] += 0.25
        drift = self.review()
        self.assertFalse(drift['matched_ids_and_route_sets'])
        self.assertTrue(drift['replay_top5_match'])
        self.assertFalse(drift['replay_logits_match'])
        self.assertEqual(drift['replay_max_abs_error'], 0.25)
        last['predictions'][0]['top5'].reverse()
        self.assertIsNone(self.review()['replay_max_abs_error'])
        for target, key, wrong in (
            (marker, 'committed', 1), (marker, 'save_ns', False), (marker, 'restore_ns', 0),
            (last, 'expert_bytes', 320*850688), (last, 'position', 0), (last, 'evaluated', 2),
            (last, 'second', 42), (last, 'gpu_reads', 1), (self.rows[0], 'gtt', 3524874240),
        ):
            old = target[key]
            target[key] = wrong
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.review()
            target[key] = old
        self.rows.append(last)
        with self.assertRaises(ValueError):
            self.review()
        self.rows.pop()
        self.rows.pop()
        with self.assertRaises(ValueError):
            self.review()

    def test_guard_durations(self):
        self.rows[7]['governor_sleep_ns'] = 100_000_000
        self.rows[-5]['governor_sleep_ns'] = 540_000_000_000
        self.assertEqual(self.review()['calibration_sleep_ns'], 540_100_000_000)
        for wrong in (True, 0, 100000000.0, 99999999, 100000001, 540_100_000_000):
            self.rows[7]['governor_sleep_ns'] = wrong
            with self.assertRaises(ValueError):
                self.review()
        self.rows[7]['governor_sleep_ns'] = 10_000_000_000
        with self.assertRaisesRegex(ValueError, 'interval'):
            self.review()
        del self.rows[7]['governor_sleep_ns']
        self.rows[-1]['governor_sleep_ns'] = 100_000_000
        with self.assertRaises(ValueError):
            self.review()

    def test_evidence(self):
        for index, key, wrong in (
            (0, 'gtt', 3522867200), (0, 'mode', 'lookup'), (0, 'host', 2010644480),
            (0, 'write_only', 1), (6, 'active_host_slots', 2000), (6, 'quarters', False),
            (7, 'key', self.rows[8]['key']), (-5, 'layer', 1), (-5, 'bound_ns', 3001),
            (-2, 'second', paired.NONE), (-2, 'rows', 1), (-1, 'gpu_reads', 1),
            (-1, 'hold_ns', 100000001), (-1, 'hits_gpu', 1), (-1, 'predictions', []),
        ):
            old = self.rows[index][key]
            self.rows[index][key] = wrong
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.review()
            self.rows[index][key] = old
        with self.assertRaises(ValueError):
            self.review(b'{"x":0,"x":1}\n')
        with self.assertRaises(ValueError):
            self.review(b'{}\n')
        self.trace.write_bytes(self.trace.read_bytes()+b'\n')
        with self.assertRaisesRegex(ValueError, 'geometry'):
            self.review()
        (self.folder/'status').write_text('30\n')
        with self.assertRaises(paired.check.FailedStatus):
            self.review()

    def test_pins(self):
        with self.assertRaisesRegex(ValueError, 'coding64'):
            paired.reference(54, 64, None)
        dummy = dict(top5=[4, 3, 2, 1, 0], logits=[4, 3, 2, 1, 0])
        control = self.folder/'control'
        control.write_text(''.join(json.dumps(dict(dummy, positions=i))+'\n' for i in range(54, 118)))
        with self.assertRaisesRegex(ValueError, 'changed native'):
            paired.reference(54, 64, control)
        with self.assertRaisesRegex(ValueError, 'geometry'):
            list(paired.geometry(self.trace, 'checkpoint', 3))


class DraftPolicy(unittest.TestCase):
    def test_budget(self):
        for build, mode, gtt, reserve in (
            ('checkpoint', 'batch', 3522867200, 0),
            ('checkpoint', 'lookup', 3589447680, 66580480),
            ('tentative', 'lookup', 3524874240, 0),
            ('checkpoint', 'prefix', 3589447680, 66580480),
            ('tentative', 'prefix', 3591454720, 66580480),
        ):
            plan, _, add = paired.budget(61, build, mode, 2048)
            self.assertEqual(plan['gtt'], gtt)
            self.assertEqual(add, 8*paired.MIB+reserve)
        for build, gtt in [('checkpoint', 2129436672), ('tentative', 2131443712)]:
            plan, _, add = paired.budget(1, build, 'trial', 0)
            self.assertEqual(plan['gtt'], gtt)
            self.assertEqual(add, 0)
            self.assertNotIn('write_only', plan)

    def test_proposal(self):
        propose = paired.propose
        self.assertEqual(propose('lookup', [4, 1, 2, 3, 5, 1, 2, 3, 7, 4, 1, 2, 3], 1), 5)
        self.assertEqual(propose('lookup', [1, 2, 3, 5, 1, 2, 3, 7, 1, 2, 3], 1), 7)
        self.assertEqual(propose('lookup', [1, 2, 3, 248044, 1, 2, 3], 1), paired.NONE)
        self.assertEqual(propose('syntax', [42, 248058, 198, 27], 1), 1628)
        self.assertEqual(propose('syntax', [42, 248058, 248059, 198], 1), paired.NONE)
        self.assertEqual(propose('syntax', [248058, 198], 1), paired.NONE)

    def test_rest(self):
        p = paired.Policy()
        for _ in range(2):
            p.observe(True, 1, 30)
        self.assertEqual(p.rest, 8)
        for _ in range(8):
            p.observe(False, 1, 20)
        self.assertEqual(p.rest, 0)
        for _ in range(3):
            p.observe(True, 2, 40)
        self.assertEqual(p.rest, 8)

    def test_replay_and_commit(self):
        # The first verified successor of the tool tag is the newline.
        ref = [([t, 4, 3, 2, 1], [5, 4, 3, 2, 1]) for t in (248058, 198, 27)]
        first = group(0, 42, paired.NONE, 0, ref[:1], 1, 1)
        for build in ('tentative', 'checkpoint'):
            journal = build == 'tentative'
            second = group(1, 248058, 198, 1, ref[1:], 2, 2, 41+journal)
            answer = paired.grouped([first, second], [42], ref, build, 'syntax')
            self.assertEqual(answer['feedback_accepted'], 1)
            self.assertEqual(answer['feedback_tokens_per_second'], 20)
            second['second'] = 0
            with self.assertRaises(ValueError):
                paired.grouped([first, second], [42], ref, build, 'reject')
            visits = 2 if journal else 3
            second = group(1, 248058, 0, 1, ref[1:2], 1, visits, 41 if journal else 82)
            third = group(2, 198, paired.NONE, 1+visits, ref[2:], 1, 1)
            answer = paired.grouped([first, second, third], [42], ref, build, 'reject')
            self.assertEqual(answer['feedback_rejected'], 1)
            self.assertEqual(answer['feedback_evaluated'], visits+1)
            self.assertEqual(answer['feedback_tokens_per_second'], 10)
            second['evaluated'] = 5-visits
            with self.assertRaisesRegex(ValueError, 'acceptance'):
                paired.grouped([first, second, third], [42], ref, build, 'reject')

    def test_prefix_feedback(self):
        inputs = [42, 43, 44]
        ref = [([t, 4, 3, 2, 1], [5, 4, 3, 2, 1]) for t in (248058, 198, 27)]
        steps = [group(0, 42, 43, 0, [], 2, 2)]
        for start in (2, 5):
            if start == 5:
                steps.append(dict(stage='prefix', committed=2, save_ns=200, restore_ns=70))
            for i, t in enumerate((44, 248058, 198)):
                steps.append(group(2+i, t, paired.NONE, start+i, ref[i:i+1], 1, 1))
        for build in ('checkpoint', 'tentative'):
            result = paired.prefix(steps, inputs, ref, build)
            self.assertTrue(result['replay_top5_match'])
            self.assertTrue(result['replay_logits_match'])
            self.assertEqual(result['warm']['feedback_ns'], 200000000)
            self.assertEqual(result['warm']['feedback_counters']['gpu_writes'], 640)
            self.assertEqual(result['warm']['feedback_tokens_per_second'], 10)
        del steps[-2]
        with self.assertRaises(ValueError):
            paired.prefix(steps, inputs, ref, 'tentative')


if __name__ == '__main__':
    unittest.main()
