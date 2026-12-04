#!/usr/bin/env python3
"""Actual Bonsai2B tied-table I/O CPU fixture, with no model-layer execution.

Run only against the separate frozen block-512 protocol. Existing 9B code and
qualification remain unchanged. Candidate norm bytes come from prepared data;
the independent C decoder and dense-Walsh reference read original source data.
"""
import argparse
import copy
import ctypes as c
import hashlib
import json
import os
os.environ['OPENBLAS_NUM_THREADS'] = '1'
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from packages.prepare_weights import verify, digest_file, canonical
from references.verify_io_paths import bind_inventory, nmse
from references.io_paths import decode_packed_tile, topk
from references.io_paths_v2 import tied_embedding_rows, tied_head_inputs, tied_vocabulary_logits, transform_v2
from references.bonsai2b_io_oracle import scalar_transform, dense_transform, final_norm

SOURCE_KEYS = ('repo', 'revision', 'file', 'published_sha256', 'published_file_bytes')
TOOLS = ('references/verify_bonsai2b_io.py', 'references/io_paths_v2.py',
         'references/bonsai2b_io_oracle.py', 'references/io_paths.py',
         'references/verify_io_paths.py', 'references/fwht.py',
         'references/prism/dequant_oracle.c', 'packages/gguf_inventory.py')
SOURCE_SNAPSHOT = {name: digest_file(ROOT / name) for name in TOOLS}


def validate_v2_inventory(inventory):
    m = inventory['metadata']
    required = {'general.architecture': 'qwen35', 'qwen35.block_count': 24,
                'qwen35.embedding_length': 2048, 'qwen35.feed_forward_length': 6144,
                'prism.hadamard.version': 2, 'prism.hadamard.block_size': 512,
                'prism.hadamard.axis': 'input-last-dimension',
                'prism.hadamard.transform': 'normalized-sylvester-walsh-hadamard',
                'prism.hadamard.sign_mode': 'explicit',
                'prism.hadamard.sign_widths': [2048, 6144],
                'prism.hadamard.inverse_weight_names': ['token_embd.weight']}
    if any(type(m.get(k)) is not type(v) or m[k] != v for k, v in required.items()):
        raise ValueError('this protocol requires exact published Bonsai2B Hadamard-v2 metadata')
    if m.get('prism.hadamard.tied_output') is not True:
        raise ValueError('the Bonsai2B output must be tied to the latent embedding')
    signs = m['prism.hadamard.sign_values']
    if not isinstance(signs, list) or len(signs) != 8192 or any(type(s) is not int or s not in (-1, 1) for s in signs):
        raise ValueError('complete exact 2048/6144-wide sign vectors required')
    table = {t['name']: t for t in inventory['tensors']}
    if ('output.weight' in table or table['token_embd.weight']['dims'] != [2048, 248320]
            or table['token_embd.weight']['codec'] != 'PTQ1_0'
            or table['output_norm.weight']['dims'] != [2048]
            or table['output_norm.weight']['codec'] != 'F32'):
        raise ValueError('the exact tied PTQ table and F32 output norm are required')
    return table, signs[:2048]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('model', 'inventory', 'prepared', 'oracle', 'protocol', 'output'):
        parser.add_argument('--' + arg, type=Path, required=True)
    args = parser.parse_args()
    tools = {name: digest_file(ROOT / name) for name in TOOLS}
    if tools != SOURCE_SNAPSHOT:
        raise ValueError('fixture source changed after loading')
    protocol = json.loads(args.protocol.read_text())
    if (protocol['protocol'] != 'BONAIRE-BONSAI2B-IO-CPU-1'
            or protocol['acceptance'] != {'decoded_weight_bit_mismatches': 0,
                'ordered_inverse_bit_mismatches': 0, 'prepared_norm_byte_mismatches': 0,
                'nmse_max': 1e-7, 'greedy_and_top10_ids_equal': True}
            or protocol['tokens'] != [0, 1, 63, 64, 127, 128, 1000, 248319]):
        raise ValueError('unexpected Bonsai2B I/O protocol or weakened acceptance')
    protocol_sha = digest_file(args.protocol)
    inv = json.loads(args.inventory.read_text())
    source = {key: inv['source'][key] for key in SOURCE_KEYS}
    if source != protocol['source'] or args.model.stat().st_size != source['published_file_bytes']:
        raise ValueError('protocol source identity differs')
    if digest_file(args.model) != source['published_sha256']:
        raise ValueError('actual original source SHA256 differs')
    verified = verify(args.prepared)
    if any(verified['source'][k] != source[k] for k in SOURCE_KEYS):
        raise ValueError('prepared source identity differs')
    with (args.prepared / 'source.header.bin').open('rb') as file:
        archived_header = file.read((32 << 20) + 1)
    bind_inventory(inv, archived_header)
    table, signs = validate_v2_inventory(inv)
    index = json.loads((args.prepared / 'weights.index.json').read_text())
    packed = {t['name']: t for t in index['tensors']}
    if 'output.weight' in packed:
        raise ValueError('a second output table violates the tied-head contract')
    original_table, original_norm = table['token_embd.weight'], table['output_norm.weight']
    packed_table, packed_norm = packed['token_embd.weight'], packed['output_norm.weight']
    if (packed_norm['codec'] != 'F32' or packed_norm['layout'] != 'source-ggml-blocks'
            or packed_norm['row_permutation'] is not None):
        raise ValueError('prepared norm must retain exact original F32 bytes')
    oracle_manifest = json.loads(args.oracle.with_suffix('.json').read_text())
    if (oracle_manifest['source_sha256'] != tools['references/prism/dequant_oracle.c']
            or oracle_manifest['binary_sha256'] != digest_file(args.oracle)):
        raise ValueError('independent C codec source/binary identity differs')
    oracle = c.CDLL(str(args.oracle))
    oracle.dequantize_row_ptq1_0.argtypes = [c.c_void_p, c.c_void_p, c.c_int64]
    oracle.dequantize_row_ptq1_0.restype = None

    def decode_c(raw):
        if not raw or len(raw) % (2048 // 128 * 28):
            raise ValueError('original PTQ row truncated')
        output = np.empty(len(raw) // 28 * 128, dtype=np.float32)
        encoded = c.create_string_buffer(raw)
        oracle.dequantize_row_ptq1_0(encoded, output.ctypes.data, output.size)
        return output.reshape(-1, 2048)

    result = {'schema_version': 1, 'protocol': protocol['protocol'], 'protocol_sha256': protocol_sha,
              'tool_sources': tools, 'semantic_donor': protocol['semantic_donor'],
              'source': source, 'prepared_manifest_sha256': verified['manifest_sha256'],
              'prepared_verification_sha256': hashlib.sha256(canonical(verified)).hexdigest(),
              'source_header_sha256': inv['header_sha256'], 'oracle': oracle_manifest,
              'numpy_version': np.__version__, 'acceptance': protocol['acceptance'],
              'contains_full_model_execution': False, 'contains_gpu_execution': False,
              'semantic_donor_graph_executed': False, 'ps4_qualified': False,
              'tied_table': {'embedding_tensor': 'token_embd.weight', 'head_tensor': 'token_embd.weight',
                             'packed_offset': packed_table['offset'], 'bytes': packed_table['bytes'],
                             'second_weight_copy': False}, 'cases': [], 'negative_controls': []}
    with args.model.open('rb') as original, (args.prepared / 'weights.bin').open('rb') as weights:
        original.seek(original_norm['absolute_offset'])
        original_norm_bytes = original.read(8192)
        weights.seek(packed_norm['offset'])
        packed_norm_bytes = weights.read(8192)
        if len(packed_norm_bytes) != 8192 or len(original_norm_bytes) != 8192:
            raise ValueError('final norm truncated')
        norm_bits = sum(a != b for a, b in zip(original_norm_bytes, packed_norm_bytes))
        result['cases'].append({'kind': 'prepared-final-norm', 'byte_mismatches': norm_bits,
                                'bytes': 8192, 'pass_gate': norm_bits == 0})
        candidate_norm_weights = np.frombuffer(packed_norm_bytes, dtype='<f4').copy()
        reference_norm_weights = np.frombuffer(original_norm_bytes, dtype='<f4').copy()
        decoded, embeddings = tied_embedding_rows(weights, packed_table, protocol['tokens'], signs)
        row_bytes = 2048 // 128 * 28
        for i, token in enumerate(protocol['tokens']):
            original.seek(original_table['absolute_offset'] + token * row_bytes)
            expected_row = decode_c(original.read(row_bytes))[0]
            expected_inverse = scalar_transform(expected_row, signs, inverse=True)
            bits = int(np.count_nonzero(decoded[i].view('<u4') != expected_row.view('<u4')))
            inverse_bits = int(np.count_nonzero(embeddings[i].view('<u4') != expected_inverse.view('<u4')))
            dense_error = nmse(embeddings[i], dense_transform(expected_row, signs, inverse=True))
            result['cases'].append({'kind': 'embedding', 'token_id': token,
                                    'decode_bit_mismatches': bits, 'ordered_inverse_bit_mismatches': inverse_bits,
                                    'dense_walsh_nmse': dense_error,
                                    'pass_gate': bits == inverse_bits == 0 and dense_error <= 1e-7})
        rng = np.random.default_rng(protocol['fixture_seed'])
        hidden = np.asarray([rng.normal(0, .3, 2048), embeddings[0],
                             np.where(np.arange(2048) % 2, -.5, .5)], dtype=np.float32)
        epsilon = inv['metadata']['qwen35.attention.layer_norm_rms_epsilon']
        rotated, references, normalized = [], [], []
        for i, vector in enumerate(hidden):
            got_norm, got_rotated = tied_head_inputs(vector, candidate_norm_weights, signs, epsilon)
            ref_norm = final_norm(vector, reference_norm_weights, epsilon)
            ref_rotated = dense_transform(ref_norm, signs)
            norm_error, rotated_error = nmse(got_norm, ref_norm), nmse(got_rotated, ref_rotated)
            ordered_bits = int(np.count_nonzero(got_rotated.view('<u4') != scalar_transform(got_norm, signs).view('<u4')))
            result['cases'].append({'kind': 'head-input', 'fixture': i, 'norm_nmse': norm_error,
                                    'dense_walsh_nmse': rotated_error, 'ordered_transform_bit_mismatches': ordered_bits,
                                    'pass_gate': max(norm_error, rotated_error) <= 1e-7 and ordered_bits == 0})
            rotated.append(got_rotated)
            references.append(ref_rotated)
            normalized.append(got_norm)
        # Evaluate known wrong graph adaptations through the same complete table.
        wrong_inputs = [transform_v2(normalized[0], signs, inverse=True),
                        scalar_transform(normalized[0], signs, block=2048),
                        tied_head_inputs(hidden[0], candidate_norm_weights + 1, signs, epsilon)[1]]
        candidate = tied_vocabulary_logits(weights, packed_table, np.asarray(rotated + wrong_inputs, dtype=np.float32))
        reference_inputs = np.asarray(references, dtype=np.float64)
        expected_logits = np.empty((3, 248320), dtype=np.float64)
        tile_bytes, full_bits, source_table_digest = 64 * row_bytes, 0, hashlib.sha256()
        for begin in range(0, 248320, 64):
            original.seek(original_table['absolute_offset'] + begin * row_bytes)
            raw = original.read(tile_bytes)
            source_table_digest.update(raw)
            matrix = decode_c(raw)
            weights.seek(packed_table['offset'] + begin // 64 * tile_bytes)
            consumed = decode_packed_tile(weights.read(tile_bytes), 2048)
            full_bits += int(np.count_nonzero(consumed.view('<u4') != matrix.view('<u4')))
            expected_logits[:, begin:begin+64] = reference_inputs @ matrix.astype(np.float64).T
        for i in range(3):
            error = nmse(candidate[i], expected_logits[i])
            actual_ids, reference_ids = topk(candidate[i]), topk(expected_logits[i].astype(np.float32))
            result['cases'].append({'kind': 'full-tied-vocabulary-head', 'fixture': i, 'rows': 248320,
                                    'weight_decode_bit_mismatches': full_bits, 'nmse': error,
                                    'top10_ids': actual_ids, 'reference_top10_ids': reference_ids,
                                    'pass_gate': full_bits == 0 and error <= 1e-7 and actual_ids == reference_ids})
        result['source_tied_table_sha256'] = source_table_digest.hexdigest()
        for kind, i in [('inverse-before-tied-head', 3), ('whole-width-2048-instead-of-block512', 4),
                        ('norm-refolded-by-adding-one', 5)]:
            error = nmse(candidate[i], expected_logits[0])
            result['negative_controls'].append({'kind': kind, 'nmse': error, 'rejected': error > 1e-7})
        inverse_error = nmse(embeddings[0], transform_v2(decoded[0], signs))
        result['negative_controls'].append({'kind': 'forward-after-embedding-lookup',
                                            'nmse': inverse_error, 'rejected': inverse_error > 1e-7})
        wrong_row = int(np.count_nonzero(decoded[0].view('<u4') != decoded[1].view('<u4')))
        result['negative_controls'].append({'kind': 'wrong-token-row', 'bit_mismatches': wrong_row,
                                            'rejected': wrong_row > 0})
    # Verify a real metadata mutation cannot make both sides silently agree.
    mutated = copy.deepcopy(inv)
    mutated['metadata']['prism.hadamard.sign_values'][0] *= -1
    try:
        bind_inventory(mutated, archived_header)
        rejected = False
    except ValueError:
        rejected = True
    result['negative_controls'].append({'kind': 'inventory-sign-mutation', 'rejected': rejected})
    if tools != {name: digest_file(ROOT / name) for name in TOOLS} or protocol_sha != digest_file(args.protocol):
        raise ValueError('fixture source/protocol changed during execution')
    result['status'] = 'pass' if (all(case['pass_gate'] for case in result['cases'])
                                 and all(case['rejected'] for case in result['negative_controls'])) else 'fail'
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_bytes(canonical(result))
    print(json.dumps({'status': result['status'], 'cases': len(result['cases']),
                      'negative_controls': len(result['negative_controls']),
                      'head_weight_bit_mismatches': full_bits}))
    return 0 if result['status'] == 'pass' else 10


if __name__ == '__main__':
    raise SystemExit(main())
