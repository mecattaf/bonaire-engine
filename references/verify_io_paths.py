#!/usr/bin/env python3
"""Actual Bonsai9B I/O slice; no model layers or GPU are executed.

Frozen acceptance: exact embedding decode bits; inverse FWHT bits match the
scalar Prism-order oracle; norm/transform/head NMSE <= 1e-7; full-vocabulary
greedy/top-10 IDs match. The independent weight oracle is pinned Prism C.
Passing does not satisfy the existing full-model B2/R5 package gate.
"""
import argparse
import ctypes as c
import hashlib
import json
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from packages.prepare_weights import verify, digest_file, canonical
from references.io_paths import decode_packed_tile, embedding_rows, head_inputs, vocabulary_logits, topk
from references.fwht import transform
from packages.gguf_inventory import Header


def nmse(a, b):
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    return float(np.sum((a - b) ** 2) / max(float(np.sum(b * b)), 1e-30))


def bind_inventory(inventory, archive_header):
    if len(archive_header) > 32 << 20:
        raise ValueError('archived source header exceeds bounded metadata policy')
    actual = Header(archive_header).inventory(inventory['source']['published_file_bytes'])
    for key in ('metadata', 'tensors', 'header_sha256', 'data_offset'):
        if inventory[key] != actual[key]:
            raise ValueError('I/O inventory differs from the verified archived source header')
    return actual


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--model', type=Path, required=True)
    p.add_argument('--inventory', type=Path, required=True)
    p.add_argument('--prepared', type=Path, required=True)
    p.add_argument('--oracle', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    inv = json.loads(args.inventory.read_text())
    source = {key: inv['source'][key] for key in
              ('repo', 'revision', 'file', 'published_sha256', 'published_file_bytes')}
    if digest_file(args.model) != source['published_sha256']:
        raise ValueError('actual source identity differs')
    prepared = verify(args.prepared)
    if any(prepared['source'][k] != source[k] for k in prepared['source']):
        raise ValueError('prepared source differs')
    with (args.prepared / 'source.header.bin').open('rb') as header:
        bind_inventory(inv, header.read((32 << 20) + 1))
    m = inv['metadata']
    if (m['qwen35.block_count'] != 32 or m['qwen35.embedding_length'] != 4096
            or m['prism.hadamard.block_size'] != 4096 or m['prism.hadamard.version'] != 1):
        raise ValueError('this slice requires the published Bonsai9B convention')
    oracle_manifest = json.loads(args.oracle.with_suffix('.json').read_text())
    if (oracle_manifest['source_sha256'] != digest_file(ROOT / 'references/prism/dequant_oracle.c')
            or oracle_manifest['binary_sha256'] != digest_file(args.oracle)):
        raise ValueError('independent C codec oracle identity differs')
    oracle = c.CDLL(str(args.oracle))
    oracle.dequantize_row_ptq1_0.argtypes = [c.c_void_p, c.c_void_p, c.c_int64]
    oracle.dequantize_row_ptq1_0.restype = None

    def decode_c(raw, columns):
        output = np.empty(len(raw) // 28 * 128, dtype=np.float32)
        original = c.create_string_buffer(raw)
        oracle.dequantize_row_ptq1_0(original, output.ctypes.data, output.size)
        return output.reshape(-1, columns)

    table = {t['name']: t for t in inv['tensors']}
    index = json.loads((args.prepared / 'weights.index.json').read_text())
    packed = {t['name']: t for t in index['tensors']}
    embed, head, norm = (table[n] for n in ('token_embd.weight', 'output.weight', 'output_norm.weight'))
    if embed['dims'] != [4096, 248320] or head['dims'] != [4096, 248320]:
        raise ValueError('the complete published embedding/head must be retained')
    signs = m['prism.hadamard.sign_values'][:4096]
    tokens = [0, 1, 63, 64, 127, 128, 1000, 248319]
    result = {'schema_version': 1, 'gate': 'published-9b-io-slice-cpu', 'status': 'running',
              'evidence_location': 'lab-cpu-actual-weights', 'source': source,
              'source_whole_file_digest_verified': True,
              'prepared_manifest_sha256': prepared['manifest_sha256'],
              'source_sha256': digest_file(ROOT / 'references/io_paths.py'),
              'protocol_sha256': digest_file(Path(__file__)),
              'fwht_oracle_sha256': digest_file(ROOT / 'references/fwht.py'),
              'runtime': {'python': sys.version, 'numpy': np.__version__,
                          'openblas_num_threads': os.environ['OPENBLAS_NUM_THREADS']},
              'oracle': oracle_manifest,
              'criteria': {'embedding_decode_bit_mismatches': 0, 'inverse_fwht_bit_mismatches': 0,
                           'nmse_max': 1e-7, 'greedy_and_top10_ids_equal': True},
              'contains_full_model_execution': False, 'ps4_qualified': False,
              'cases': [], 'negative_controls': []}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(canonical(result))
    with args.model.open('rb') as original, (args.prepared / 'weights.bin').open('rb') as weights:
        decoded, actual_embeddings = embedding_rows(weights, packed['token_embd.weight'], tokens, signs)
        expected_embeddings = []
        for i, token in enumerate(tokens):
            row_bytes = 4096 // 128 * 28
            original.seek(embed['absolute_offset'] + token * row_bytes)
            expected = decode_c(original.read(row_bytes), 4096)[0]
            expected_inverse = np.array(transform(expected.tolist(), signs, inverse=True), dtype=np.float32)
            expected_embeddings.append(expected_inverse)
            bits = int(np.count_nonzero(decoded[i].view('<u4') != expected.view('<u4')))
            inverse_bits = int(np.count_nonzero(actual_embeddings[i].view('<u4') != expected_inverse.view('<u4')))
            result['cases'].append({'kind': 'embedding', 'token_id': token,
                                    'decode_bit_mismatches': bits, 'inverse_fwht_bit_mismatches': inverse_bits,
                                    'pass_gate': bits == 0 and inverse_bits == 0})
        original.seek(norm['absolute_offset'])
        norm_weights = np.frombuffer(original.read(norm['bytes']), dtype='<f4').copy()
        rng = np.random.default_rng(907)
        hidden = np.array([rng.normal(0, 0.3, 4096), actual_embeddings[0],
                           np.where(np.arange(4096) % 2, -0.5, 0.5)], dtype=np.float32)
        rotated, references = [], []
        epsilon = m['qwen35.attention.layer_norm_rms_epsilon']
        for i, vector in enumerate(hidden):
            actual_norm, actual_rot = head_inputs(vector, norm_weights, signs, epsilon)
            expected_norm = (vector.astype(np.float64) /
                             np.sqrt(np.mean(vector.astype(np.float64) ** 2) + epsilon) * norm_weights).astype(np.float32)
            expected_rot = np.array(transform(expected_norm.tolist(), signs), dtype=np.float32)
            norm_error, rotated_error = nmse(actual_norm, expected_norm), nmse(actual_rot, expected_rot)
            result['cases'].append({'kind': 'head-input', 'fixture': i, 'norm_nmse': norm_error,
                                    'transformed_nmse': rotated_error,
                                    'pass_gate': max(norm_error, rotated_error) <= 1e-7})
            rotated.append(actual_rot)
            references.append(expected_rot)
        rotated = np.asarray(rotated, dtype=np.float32)
        references = np.asarray(references, dtype=np.float32)
        candidate = vocabulary_logits(weights, packed['output.weight'], rotated)
        expected_logits = np.empty_like(candidate, dtype=np.float64)
        tile_bytes = 64 * 4096 // 128 * 28
        full_head_bits = 0
        head_digest = hashlib.sha256()
        for begin in range(0, 248320, 64):
            original.seek(head['absolute_offset'] + begin // 64 * tile_bytes)
            raw = original.read(tile_bytes)
            head_digest.update(raw)
            matrix = decode_c(raw, 4096)
            weights.seek(packed['output.weight']['offset'] + begin // 64 * tile_bytes)
            consumed = decode_packed_tile(weights.read(tile_bytes), 4096)
            full_head_bits += int(np.count_nonzero(consumed.view('<u4') != matrix.view('<u4')))
            expected_logits[:, begin:begin + 64] = references.astype(np.float64) @ matrix.astype(np.float64).T
        for i in range(len(hidden)):
            expected = expected_logits[i].astype(np.float32)
            error = nmse(candidate[i], expected_logits[i])
            k_actual, k_expected = topk(candidate[i]), topk(expected)
            result['cases'].append({'kind': 'full-vocabulary-head', 'fixture': i, 'rows': 248320,
                                    'weight_decode_bit_mismatches': full_head_bits, 'nmse': error,
                                    'top10_ids': k_actual, 'reference_top10_ids': k_expected,
                                    'pass_gate': full_head_bits == 0 and error <= 1e-7 and k_actual == k_expected})
        result['head_tensor_sha256'] = head_digest.hexdigest()
        # A wrong scale must fail the fixed numerical gate, and a wrong token
        # row must fail the embedding identity check. These are negative controls.
        bad = candidate[0].astype(np.float64) * 1.001
        bad_nmse = nmse(bad, expected_logits[0])
        wrong_row = int(np.count_nonzero(decoded[0].view('<u4') != decoded[1].view('<u4')))
        result['negative_controls'] = [{'kind': 'wrong-head-scale', 'nmse': bad_nmse,
                                        'rejected': bad_nmse > 1e-7},
                                       {'kind': 'wrong-token-row', 'bit_mismatches': wrong_row,
                                        'rejected': wrong_row > 0}]
    result['status'] = 'pass' if (all(x['pass_gate'] for x in result['cases'])
                                 and all(x['rejected'] for x in result['negative_controls'])) else 'fail'
    args.output.write_bytes(canonical(result))
    print(json.dumps({'status': result['status'], 'cases': len(result['cases']),
                      'head_weight_bit_mismatches': full_head_bits}))
    return 0 if result['status'] == 'pass' else 10


if __name__ == '__main__':
    raise SystemExit(main())
