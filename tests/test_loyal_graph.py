"""Offline ABI, binding and evidence checks. No donor inputs or GPU required."""
import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'references/loyal_gpu'
KERNELS = ROOT / 'kernels'
STATE = KERNELS / 'loyal-graph-state/lab'
INDEX = KERNELS / 'loyal-graph-index/lab'
FIXTURES = ROOT / 'qualification/evidence/2026-12-21/loyal'
sys.path.insert(0, str(ROOT))
from engines.loyal.bonaire.generate_manifest import BUNDLES, generate
from engines.loyal.plan import REVISION


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class GraphTests(unittest.TestCase):
    def modules(self, receipt, names):
        self.assertFalse(receipt['console_qualified'])
        self.assertEqual(set(receipt['modules']), set(names))
        for name, binding in receipt['modules'].items():
            if name == 'loyal-graph-index/lab':
                manifest = read(INDEX / 'grouped-manifest.json')
                source = INDEX / 'grouped.cl'
            elif name == 'loyal-graph/lab':
                manifest = read(KERNELS / name / 'prompt-manifest.json')
                source = KERNELS / name / 'prompt.cl'
            else:
                folder = KERNELS / name
                manifest = read(folder / 'lab/manifest.json')
                source, = folder.glob('*.cl')
            self.assertEqual(manifest['target'], 'gfx1151')
            self.assertEqual(manifest['wavefront_size'], 64)
            self.assertEqual(manifest['feature_defines'], [])
            self.assertEqual(binding['source'], sha(source))
            self.assertEqual(binding['source'], manifest['source_sha256'])
            self.assertEqual(binding['module'], manifest['module_sha256'])

    def test_linux_vm_manifest(self):
        # Reparse all seven canonical packages and replay only pinned VM literal edits.
        self.assertEqual(generate(), (ROOT / 'engines/loyal/bonaire/manifest.h').read_text())
        for name, count in [('loyal-graph', 3), ('loyal-graph-state', 16), ('loyal-graph-index', 3)]:
            manifest = read(KERNELS / name / 'manifest.json')
            lab = read(KERNELS / name / 'lab/manifest.json')
            self.assertEqual(len(manifest['kernels']), count)
            for record in manifest['kernels']:
                self.assertEqual(record['scratch_bytes'], 0)
                sibling = lab['kernels'][record['name']]
                for field in ('kernarg_size', 'local_dims', 'kernarg_schema', 'wavefront_size'):
                    self.assertEqual(record[field], sibling[field])

    def test_dense_projection(self):
        r = read(KERNELS / 'loyal-graph/lab/receipt.json')
        self.modules(r, ['loyal-graph'])
        self.assertEqual(r['driver_sha256'], sha(LAB / 'device.py'))
        self.assertEqual(r['check_sha256'], sha(LAB / 'projection.py'))
        self.assertEqual(r['exact_input_rows'], [0, 727, 248319])
        self.assertEqual(r['launches'], dict(loyal_embed=3, loyal_u8_mv=18, loyal_bf16_mv=6))
        self.assertEqual(len(r['cases']), 24)
        self.assertIn(('lm_head.weight', 248320), [(c['name'], c['rows']) for c in r['cases']])
        for case in r['cases']:
            self.assertTrue(0 <= case['nmse'] <= 1e-10)

    def test_sparse_attention(self):
        r = read(INDEX / 'receipt.json')
        self.modules(r, ['loyal-graph-index'])
        self.assertEqual(r['check_sha256'], sha(LAB / 'index.py'))
        self.assertTrue(r['exact_positions'])
        counts = {c['count'] for c in r['cases']}
        self.assertTrue({1, 63, 64, 65, 2048, 2051, 2052, 16383, 16384} <= counts)
        for c in r['cases']:
            self.assertTrue(0 <= c['nmse'] <= 1e-10)
            self.assertEqual(c['selected'], min(c['count'], 2048 + c['count'] % 4))

    def test_probe_resources(self):
        r = read(KERNELS / 'loyal-graph/lab/pressure.json')
        self.assertFalse(r['console_qualified'])
        self.assertEqual(r['check_sha256'], sha(LAB / 'pressure.py'))
        self.assertIn('-mcpu=bonaire', r['flags'])
        for source, module in r['modules'].items():
            self.assertEqual(module['source_sha256'], sha(KERNELS / source))
            self.assertEqual(module['forbidden'], 0)
            for record in module['kernels'].values():
                self.assertEqual(record['scratch'], 0)

    def test_grouped_keys_lab_only(self):
        r = read(INDEX / 'grouped.json')
        self.modules(r, ['loyal-graph-index', 'loyal-graph-index/lab'])
        self.assertEqual(r['check_sha256'], sha(LAB / 'grouped.py'))
        self.assertTrue(r['exact_scores'])
        self.assertEqual(r['cases'][-1]['count'], 16384)
        for case in r['cases']:
            self.assertEqual(set(case['samples_us']), {'1', '2', '4', '8'})
            for times in case['samples_us'].values():
                self.assertEqual(len(times), r['rounds'])
                self.assertGreater(min(times), 0)

    def test_recall(self):
        for length in (2112, 16378):
            r = read(STATE / f'recall{length}.json')
            self.modules(r, BUNDLES)
            self.assertEqual(r['revision'], REVISION)
            self.assertEqual(r['script_sha256'], sha(LAB / 'recall.py'))
            self.assertTrue(r['greedy'])
            self.assertEqual(r['prompt_tokens'], length)
            self.assertEqual(r['query_start'], length - 29)
            positions = r['total_positions']
            self.assertEqual(positions, length + len(r['greedy_ids']))
            self.assertEqual(r['sparse_steps'], 10 * (positions - 2051))
            self.assertEqual(r['launches']['loyal_attn_merge'], 10 * positions)
            self.assertEqual(r['launches']['loyal_router'], 40 * positions)
            self.assertEqual(r['launches']['loyal_ple_row'], positions)
            self.assertEqual(r['expected'], '728491')
            self.assertTrue(r['exact_digits'])
            self.assertEqual(r['response'], r['expected'])
            self.assertEqual(sum(r['launches'].values()), positions * 1410 + 42)

    def test_prompt_reuse_lab_only(self):
        r = read(KERNELS / 'loyal-graph/lab/prompt.json')
        self.modules(r, ['loyal-graph/lab'])
        self.assertEqual(r['revision'], REVISION)
        self.assertEqual(r['check_sha256'], sha(LAB / 'prompt.py'))
        self.assertEqual(r['timing_sha256'], sha(LAB / 'grouped.py'))
        self.assertEqual(r['projection_sha256'], sha(KERNELS / 'loyal-graph/projection.cl'))
        self.assertTrue(r['exact_outputs'])
        self.assertEqual(len(r['cases']), 9)
        self.assertEqual(sum(c['matrices'] for c in r['cases']), 422)
        self.assertEqual(sum(c['matrices'] * c['rows'] * c['width'] * 65 // 64
                             for c in r['cases']), 1802444800)
        for case in r['cases']:
            self.assertEqual(set(case['samples_us']), {'1', '2', '4', '8'})
            for times in case['samples_us'].values():
                self.assertEqual(len(times), r['rounds'])
                self.assertGreater(min(times), 0)

    def test_full_steps(self):
        for name, fixture, indexed in [('receipt', 'coding', False), ('indexed', 'coding', True),
                                       ('review', 'review', True)]:
            r = read(STATE / f'{name}.json')
            self.modules(r, BUNDLES if indexed else BUNDLES[:-1])
            self.assertEqual(r['indexed'], indexed)
            self.assertEqual(r['revision'], REVISION)
            for path, digest in r['source_sha256'].items():
                if path.startswith('references/loyal_gpu/'):
                    self.assertEqual(digest, sha(ROOT / path))
            tokens = read(FIXTURES / f'{fixture}.json')
            n = len(tokens) + len(r['greedy_ids'])
            self.assertEqual(r['prompt_tokens'], len(tokens))
            self.assertEqual(r['positions'], n)
            self.assertEqual([x['token'] for x in r['details']], tokens + r['greedy_ids'])
            self.assertEqual(r['logits_compared'], n * 248320)
            self.assertEqual(r['ordered_expert_ids'], n * 320)
            self.assertEqual(len(r['max_router_relative_l2_by_layer']), 40)
            self.assertEqual(len(r['max_hidden_relative_l2_by_layer']), 40)
            self.assertEqual(r['launches']['loyal_router'], 40 * n)
            self.assertEqual(r['launches']['loyal_prepare_qkv'], 10 * n)
            self.assertEqual(r['launches']['loyal_delta_step'], 30 * n)
            self.assertEqual(r['launches']['loyal_ple_row'], n)
            self.assertEqual(sum(r['launches'].values()), n * (1416 if indexed else 1396))
            self.assertEqual(r['changed_route_sets'],
                             sum(len(d['route_set_differences']) for d in r['details']))
            self.assertEqual(r['top5_matches'],
                             sum(d['top5'] == d['cpu_top5'] for d in r['details']))
            self.assertEqual(r['max_logit_relative_l2'],
                             max(d['logit_error']['relative_l2'] for d in r['details']))
            self.assertEqual(r['top1_matches'], n)
            if fixture == 'coding':
                self.assertEqual(r['greedy_ids'], [292, 271, 727, 1822])
                self.assertEqual(r['top5_matches'], n)
                self.assertEqual(r['mismatched_ids'], 2 if indexed else 0)
                self.assertEqual(r['changed_route_sets'], 0)
                self.assertLess(r['max_logit_relative_l2'], 1e-4)
            else:
                self.assertEqual(r['top5_matches'], 162)
                self.assertEqual(r['mismatched_ids'], 63)
                self.assertEqual(r['changed_route_sets'], 6)
                self.assertEqual([x['position'] for x in r['details']
                                  if x['route_set_differences']], [16, 24])
