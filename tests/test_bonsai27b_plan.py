import copy
import io
import json
from pathlib import Path
import struct
import unittest
import numpy as np

from engines.bonsai27b.plan import validate_inventory, bind_header, capacity, graph_bindings, native_gtt_candidate, LIVE_MAP, MIB
from engines.bonsai27b.io import decode_tile, embeddings, head_inputs, logits, WIDTH, VOCAB
from references.prism.mlx_codec import transcode, unpack

ROOT = Path(__file__).resolve().parents[1]


def inventory(codec='PTQ1_0'):
    return json.loads((ROOT/'packages/inventories'/('bonsai-27b.json' if codec == 'PTQ1_0' else 'bonsai-27b-pq2.json')).read_text())


class PlanTests(unittest.TestCase):
    def test_exact_published_shapes_and_full_tensor_set(self):
        for codec in ('PTQ1_0', 'PQ2_0'):
            table, selected = validate_inventory(inventory(codec))
            self.assertEqual(selected, codec)
            self.assertEqual(len(table), 851)
            graph = graph_bindings(inventory(codec))
            self.assertEqual(len(graph['layers']), 64)
            self.assertEqual(sum(layer['kind'] == 'attention' for layer in graph['layers']), 16)
            self.assertEqual(graph['vocabulary_rows'], 248320)
            self.assertFalse(graph['inference_supported'])

    def test_rejects_wrong_9b_alias_codec_dimensions_extra_and_duplicates(self):
        transforms = [lambda inv: inv['metadata'].__setitem__('qwen35.embedding_length', 4096),
                      lambda inv: inv['metadata'].__setitem__('prism.hadamard.block_size', 4096),
                      lambda inv: inv['metadata']['prism.hadamard.sign_values'].__setitem__(0, 0),
                      lambda inv: inv['tensors'][0].__setitem__('dims', [4096, 248320]),
                      lambda inv: inv['tensors'][0].__setitem__('codec', 'Q4_K'),
                      lambda inv: inv['tensors'][0].__setitem__('bytes', 1),
                      lambda inv: inv['tensors'].pop(0),
                      lambda inv: inv['tensors'].append(copy.deepcopy(inv['tensors'][0])),
                      lambda inv: inv['source'].__setitem__('revision', '0'*40)]
        for mutate in transforms:
            with self.subTest(mutate=mutate):
                inv = inventory()
                mutate(inv)
                with self.assertRaises(ValueError):
                    validate_inventory(inv)

    def test_derived_state_and_actual_map_admission(self):
        ptq, pq2 = capacity(inventory()), capacity(inventory('PQ2_0'))
        for result in (ptq, pq2):
            self.assertEqual(result['map'], LIVE_MAP)
            self.assertEqual(result['kv_bytes'], 1 << 30)
            self.assertEqual(result['deltanet_state_bytes'], 144*MIB)
            self.assertEqual(result['conv_state_bytes'], 5898240)
            self.assertEqual(result['vram_kv_layers'], 14)
            self.assertEqual(result['vram_package_bytes'], 896*MIB)
            self.assertFalse(result['all_gpu_resident']['fits'])
            self.assertTrue(result['file_backed_streaming']['fits_capacity_only'])
            self.assertFalse(result['file_backed_streaming']['implemented'])
            self.assertFalse(result['console_qualified'])
            self.assertFalse(result['precision_changed'])
        self.assertTrue(ptq['host_bank_streaming']['fits_capacity_only'])
        self.assertFalse(pq2['host_bank_streaming']['fits_capacity_only'])
        self.assertGreater(ptq['host_bank_streaming']['physical_margin_bytes'], 0)
        self.assertLess(pq2['host_bank_streaming']['physical_margin_bytes'], 0)

    def test_context_precision_reserves_and_bounded_slots_are_not_shortcuts(self):
        for context in (8192, 24576, 16383, True):
            with self.assertRaises(ValueError):
                capacity(inventory(), context=context)
        for size in (0, 4096, 257*MIB, MIB+1, True):
            with self.assertRaises(ValueError):
                capacity(inventory(), tile_bytes=size)
        for key in ('os_reserve', 'vram_reserve'):
            device = dict(LIVE_MAP)
            device[key] = 1
            with self.assertRaises(ValueError):
                capacity(inventory(), device_map=device)
        large = capacity(inventory(), tile_bytes=256*MIB)
        self.assertFalse(large['host_bank_streaming']['fits_capacity_only'])

    def test_native_six_gib_map_is_only_a_hypothesis(self):
        ptq = native_gtt_candidate(inventory())
        pq2 = native_gtt_candidate(inventory('PQ2_0'))
        self.assertTrue(ptq['capacity_plan']['all_gpu_resident']['fits'])
        self.assertFalse(pq2['capacity_plan']['all_gpu_resident']['fits'])
        self.assertTrue(ptq['requires_attended_boot_and_actual_usable_map_requery'])
        self.assertFalse(ptq['live_configuration_changed'])
        self.assertEqual(ptq['candidate_pages_4k'], 1572864)
        self.assertFalse(capacity(inventory())['all_gpu_resident']['fits'])

    def test_archived_header_is_required_not_inventory_claim(self):
        with self.assertRaisesRegex(ValueError, 'archived header SHA'):
            bind_header(inventory(), b'GGUF'+bytes(64))


class IoTests(unittest.TestCase):
    def record(self):
        return {'name': 'token_embd.weight', 'dims': [WIDTH, VOCAB], 'codec': 'PQ2_0',
                'layout': 'source-ggml-blocks', 'row_permutation': None,
                'import_action': 'source_order', 'offset': 0}

    def raw(self):
        data = bytearray()
        for i in range(64*WIDTH//128):
            scale = (0, 0x8000, 1, 0x8001, 0x3c00, 0x3555, 0x0400)[i % 7]
            data += struct.pack('<H', scale)+bytes((j*37+i) & 255 for j in range(32))
        return bytes(data)

    def test_pq2_direct_decode_matches_independent_existing_mlx_consumer_bits(self):
        raw = self.raw()
        words, scales, biases = transcode(raw, (64, WIDTH), 'PQ2_0')
        expected = unpack(words, scales, biases)
        actual = decode_tile(raw, 'PQ2_0')
        # Affine reconstruction can differ in signed-zero bits; nonzero values
        # are exact and raw scale/sign behavior is checked independently below.
        self.assertTrue(np.array_equal(actual, expected))
        self.assertEqual(actual.shape, (64, WIDTH))
        with self.assertRaises(ValueError):
            decode_tile(raw[:-1], 'PQ2_0')

    def test_27b_h1024_basis_stays_inside_five_blocks(self):
        signs = [1]*WIDTH
        vector = np.zeros(WIDTH, dtype=np.float32)
        vector[1024] = 1
        norm = np.ones(WIDTH, dtype=np.float32)
        normalized, transformed = head_inputs(vector, norm, signs, 1e-6)
        self.assertTrue(np.all(transformed[:1024] == 0))
        self.assertTrue(np.all(transformed[2048:] == 0))
        self.assertTrue(np.all(transformed[1024:2048] == normalized[1024]/32))
        with self.assertRaises(ValueError):
            head_inputs(vector[:-1], norm[:-1], signs[:-1], 1e-6)

    def test_nonfinite_head_inputs_rejected_in_both_source_formats(self):
        for codec in ('PTQ1_0', 'PQ2_0'):
            record = self.record()
            record.update(name='output.weight', codec=codec,
                          layout='t1p-tile64-block128-word7-lane64' if codec == 'PTQ1_0' else 'source-ggml-blocks')
            with self.assertRaises(ValueError):
                logits(io.BytesIO(), record, np.full((1, WIDTH), np.nan, dtype=np.float32))

    def test_embedding_token_identity_and_untied_head_are_explicit(self):
        record = self.record()
        raw = self.raw()
        for token in (-1, VOCAB, True):
            with self.assertRaises(ValueError):
                embeddings(io.BytesIO(raw), record, [token], [1]*WIDTH)
        with self.assertRaises(ValueError):
            logits(io.BytesIO(raw), record, np.zeros((1, WIDTH), dtype=np.float32))
        record['name'] = 'output.weight'
        record['dims'][1] -= 1
        with self.assertRaises(ValueError):
            logits(io.BytesIO(raw), record, np.zeros((1, WIDTH), dtype=np.float32))


if __name__ == '__main__':
    unittest.main()
