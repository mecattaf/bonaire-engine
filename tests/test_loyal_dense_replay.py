"""Model-free placement checks for the pinned 27B layer geometry."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from engines.loyal import dense_replay as d

ROOT = Path(__file__).resolve().parents[1]


def geometry():
    def tensor(name, size, codec='F32'):
        return dict(name=name, bytes=size, codec=codec)
    yield tensor(d.EMBED, 417177600, 'Q2_K')
    yield tensor('output.weight', 546304000, 'Q3_K')
    yield tensor('output_norm.weight', 20480)
    for i in range(64):
        prefix = f'blk.{i}.'
        shapes = dict(ffn_down=(17408, 5120), ffn_up=(5120, 17408), ffn_gate=(5120, 17408))
        misc = {'attn_norm.weight': 5120, 'post_attention_norm.weight': 5120}
        if i % 4 == 3:
            shapes.update(attn_q=(5120, 12288), attn_k=(5120, 1024), attn_v=(5120, 1024),
                          attn_output=(6144, 5120))
            misc.update({'attn_q_norm.weight': 256, 'attn_k_norm.weight': 256})
        else:
            shapes.update(attn_gate=(5120, 6144), attn_qkv=(5120, 10240), ssm_out=(6144, 5120))
            misc.update({'ssm_a': 48, 'ssm_dt.bias': 48, 'ssm_conv1d.weight': 40960,
                         'ssm_norm.weight': 128})
            for name in ('ssm_alpha', 'ssm_beta'):
                yield tensor(prefix+name+'.weight', 5120*48*2, 'F16')
        for name, count in misc.items():
            yield tensor(prefix+name, count*4)
        for name, (width, rows) in shapes.items():
            yield tensor(prefix+name+'.weight', width*rows//256*54, 'TQ1_0')


class DensePlacement(unittest.TestCase):
    def test_capacity_and_boundaries(self):
        src = list(geometry())
        sizes = {t['name']: t['bytes'] for t in src}
        cap, hot, bank, tails, kv, slots = d.layout(src)
        report = json.loads((ROOT/'qualification/evidence/2026-12-21/loyal/dense-replay.json').read_text())
        self.assertEqual(report['sha256'], d.SOURCE_SHA)
        self.assertEqual(cap, report['capacity'])
        self.assertLessEqual(cap['gtt_bytes'] + 64*d.MIB, d.GTT)
        self.assertGreater(cap['physical_margin_bytes'], 0)
        self.assertLess(cap['minimum_usable_gtt_for_no_staging_including_reserve'], 6*1024*d.MIB)
        self.assertEqual(set(hot) | set(bank), set(sizes) - {d.EMBED})
        self.assertFalse(set(hot) & set(bank))
        self.assertIn('output.weight', hot)
        self.assertEqual(len(list(d.groups())), 256)
        self.assertEqual(len({n for g in d.groups() for n in g}), 400)
        for mapping, start, end in [(hot, 0, kv), (bank, 0, cap['host_bank_bytes']),
                                    ({n: v[0] for n, v in tails.items()}, kv, slots)]:
            cursor = start
            for name, offset in sorted(mapping.items(), key=lambda item: item[1]):
                self.assertGreaterEqual(offset, cursor)
                self.assertEqual(offset % 256, 0)
                cursor = offset + sizes[name]
            self.assertLessEqual(cursor, end)
        for name, (at, last) in tails.items():
            plane = (at - kv) // d.PLANE
            begin = kv + plane*d.PLANE
            self.assertLessEqual(at + sizes[name], begin + d.PLANE)
            self.assertLessEqual(begin + last*d.ROW, at)
            self.assertGreater(begin + (last+1)*d.ROW, at)
        for sweep in report['sweeps']:
            copied = [n for n in bank if n not in tails or sweep['live_positions'] > tails[n][1]]
            self.assertEqual(sum(sizes[n] for n in copied), sweep['staged_bytes_per_sweep'])
            self.assertEqual(len(copied), sweep['copies'])
            self.assertEqual(sweep['verified_weights'], 850)
        self.assertEqual(report['sweeps'][-1]['live_positions'], d.CONTEXT)
        self.assertEqual(report['sweeps'][-1]['tail_hits'], 0)

    def test_rejects_bad_inputs(self):
        src = list(geometry())
        with self.assertRaises(ValueError):
            d.layout(src + [src[-1]])
        with self.assertRaises(ValueError):
            d.layout(src[:-1])
        with tempfile.TemporaryFile() as f, self.assertRaisesRegex(ValueError, 'wrong file size'):
            d.replay(f)

    def test_unchanged_reference_receipts(self):
        base = ROOT/'references/loyal_dense'
        ref = json.loads((base/'receipt.json').read_text())
        self.assertEqual(ref['model_sha256'], d.SOURCE_SHA)
        self.assertEqual(ref['context'], d.CONTEXT)
        self.assertFalse(ref['console_qualified'])
        for name in ('smoke.cpp', 'sum.json', 'square.json'):
            self.assertEqual(hashlib.sha256((base/name).read_bytes()).hexdigest(), ref['sha256'][name])
        for case in ('sum', 'square'):
            steps = json.loads((base/(case+'.json')).read_text())['steps']
            self.assertEqual(''.join(step['piece'] for step in steps[:-1]), ref['answer_checks'][case]['actual'])

    def test_jaguar_reference_tokens(self):
        base = ROOT/'references/loyal_dense'
        for case in ('sum.json', 'square.json'):
            native = json.loads((base/case).read_text())
            portable = json.loads((base/'jaguar'/case).read_text())
            self.assertTrue(portable['eog'])
            self.assertEqual(portable['prompt_ids'], native['prompt_ids'])
            self.assertEqual([s['token'] for s in portable['steps']], [s['token'] for s in native['steps']])
