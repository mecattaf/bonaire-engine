#!/usr/bin/env python3
"""Frozen actual PTQ/PQ 27B vocabulary I/O proof; no full model or GPU runs."""
import argparse
import ctypes as c
import hashlib
import json
import os
for variable in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'BLIS_NUM_THREADS'):
    os.environ[variable] = '1'
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from engines.bonsai27b.plan import bind_header, capacity, graph_bindings, digest, native_gtt_candidate
from engines.bonsai27b.io import embeddings, head_inputs, logits, decode_tile, WIDTH, VOCAB
from packages.prepare_weights import verify, digest_file, canonical
from references.io_paths import topk
from references.fwht import transform


def nmse(actual, expected):
    a, b = np.asarray(actual, dtype=np.float64), np.asarray(expected, dtype=np.float64)
    return float(np.sum((a-b)**2)/max(float(np.sum(b*b)), 1e-30))


def ordered(values, signs, inverse=False):
    return np.concatenate([np.asarray(transform(values[i:i+1024].tolist(), signs[i:i+1024],
                                                 inverse=inverse), dtype=np.float32)
                           for i in range(0, WIDTH, 1024)])


def dense(values, signs, block=1024, inverse=False):
    index = np.arange(block, dtype=np.uint32)
    bits = index[:, None] & index[None, :]
    for shift in (16, 8, 4, 2, 1):
        bits ^= bits >> shift
    matrix = np.where(bits & 1, -1.0, 1.0)/np.sqrt(float(block))
    x, s = np.asarray(values, dtype=np.float64).reshape(-1, block), np.asarray(signs).reshape(-1, block)
    y = (x if inverse else x*s) @ matrix.T
    return ((y*s) if inverse else y).astype(np.float32).reshape(-1)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('model', 'inventory', 'prepared', 'oracle', 'out'):
        p.add_argument('--'+key, type=Path, required=True)
    a = p.parse_args()
    protocol_file = Path(__file__).with_name('protocol.json')
    protocol = json.loads(protocol_file.read_text())
    criteria = {'decoded_weight_bit_mismatches': 0, 'ordered_inverse_bit_mismatches': 0,
                'prepared_norm_byte_mismatches': 0, 'nmse_max': 1e-7,
                'greedy_and_top10_ids_equal': True}
    if (protocol['protocol'] != 'BONAIRE-BONSAI27B-IO-CPU-1' or protocol['acceptance'] != criteria
            or protocol['tokens'] != [0, 1, 63, 64, 127, 128, 1000, 248319]):
        raise ValueError('frozen 27B I/O protocol changed')
    inv = json.loads(a.inventory.read_text())
    with (a.prepared/'source.header.bin').open('rb') as f:
        table, codec = bind_header(inv, f.read((32 << 20)+1))
    source = {key: inv['source'][key] for key in ('repo', 'revision', 'file',
              'published_sha256', 'published_file_bytes')}
    if (a.model.stat().st_size != source['published_file_bytes']
            or digest_file(a.model) != source['published_sha256']):
        raise ValueError('actual published whole-file source identity differs')
    prepared = verify(a.prepared)
    if any(prepared['source'][k] != source[k] for k in prepared['source']):
        raise ValueError('prepared source identity differs')
    index = json.loads((a.prepared/'weights.index.json').read_text())
    packed = {t['name']: t for t in index['tensors']}
    sign = inv['metadata']['prism.hadamard.sign_values'][:WIDTH]
    epsilon = inv['metadata']['qwen35.attention.layer_norm_rms_epsilon']
    oracle_build = json.loads(a.oracle.with_suffix('.json').read_text())
    if (oracle_build['binary_sha256'] != digest_file(a.oracle)
            or set(oracle_build['source_files']) != {'engines/bonsai27b/oracle.c',
                'references/prism/dequant_oracle.c', 'engines/bonsai27b/oracle-provenance.json'}
            or any(digest_file(ROOT/name) != sha for name, sha in oracle_build['source_files'].items())):
        raise ValueError('independent source-bound oracle build differs')
    oracle = c.CDLL(str(a.oracle))
    dequant = getattr(oracle, 'dequantize_row_'+codec.lower())
    dequant.argtypes = [c.c_void_p, c.c_void_p, c.c_int64]
    dequant.restype = None

    def source_decode(raw):
        size = 28 if codec == 'PTQ1_0' else 34
        output = np.empty(len(raw)//size*128, dtype=np.float32)
        original = c.create_string_buffer(raw)
        dequant(original, output.ctypes.data, output.size)
        return output.reshape(-1, WIDTH)

    files = ['engines/bonsai27b/verify_io.py', 'engines/bonsai27b/io.py',
             'engines/bonsai27b/plan.py', 'engines/bonsai27b/oracle.c',
             'references/prism/dequant_oracle.c', 'references/io_paths.py', 'references/fwht.py']
    result = {'schema_version': 1, 'gate': 'published-27b-io-cpu', 'status': 'running',
              'evidence_location': 'Strix-cpu-actual-weights', 'codec': codec, 'source': source,
              'source_whole_file_digest_verified': True,
              'prepared_manifest_sha256': prepared['manifest_sha256'],
              'protocol_sha256': digest_file(protocol_file), 'criteria': criteria,
              'tool_sources': {name: digest_file(ROOT/name) for name in files},
              'oracle_binary_sha256': digest_file(a.oracle), 'oracle_build': oracle_build,
              'contains_full_model_execution': False, 'gpu_execution': False,
              'console_qualified': False, 'cases': [], 'negative_controls': []}
    a.out.mkdir(parents=True, exist_ok=False)

    def save():
        (a.out/'io.json').write_bytes(canonical(result))

    save()
    (a.out/'capacity.json').write_bytes(canonical(capacity(inv)))
    (a.out/'native-gtt6g-capacity.json').write_bytes(canonical(native_gtt_candidate(inv)))
    (a.out/'graph.json').write_bytes(canonical(graph_bindings(inv)))
    with a.model.open('rb') as original, (a.prepared/'weights.bin').open('rb') as weights:
        decoded, embedded = embeddings(weights, packed['token_embd.weight'], protocol['tokens'], sign)
        row_bytes = WIDTH//128*(28 if codec == 'PTQ1_0' else 34)
        for i, token in enumerate(protocol['tokens']):
            original.seek(table['token_embd.weight']['absolute_offset']+token*row_bytes)
            expected = source_decode(original.read(row_bytes))[0]
            inverse = ordered(expected, sign, inverse=True)
            exact = int(np.count_nonzero(decoded[i].view('<u4') != expected.view('<u4')))
            inverse_bits = int(np.count_nonzero(embedded[i].view('<u4') != inverse.view('<u4')))
            dense_error = nmse(embedded[i], dense(expected, sign, inverse=True))
            result['cases'].append({'kind': 'embedding', 'token_id': token,
                'decoded_weight_bit_mismatches': exact, 'ordered_inverse_bit_mismatches': inverse_bits,
                'dense_inverse_nmse': dense_error,
                'pass_gate': exact == 0 and inverse_bits == 0 and dense_error <= 1e-7})
        original.seek(table['output_norm.weight']['absolute_offset'])
        norm_raw = original.read(table['output_norm.weight']['bytes'])
        weights.seek(packed['output_norm.weight']['offset'])
        candidate_raw = weights.read(packed['output_norm.weight']['bytes'])
        mismatch = sum(x != y for x, y in zip(norm_raw, candidate_raw))
        if len(norm_raw) != len(candidate_raw):
            raise ValueError('prepared norm extent differs')
        result['prepared_norm_byte_mismatches'] = mismatch
        candidate_norm = np.frombuffer(candidate_raw, dtype='<f4').copy()
        original_norm = np.frombuffer(norm_raw, dtype='<f4').copy()
        hidden = np.asarray([np.random.default_rng(2705).normal(0, 0.3, WIDTH), embedded[0],
                             np.where(np.arange(WIDTH)%2, -0.25, 0.25)], dtype=np.float32)
        transformed, reference = [], []
        for i, vector in enumerate(hidden):
            normalized, actual = head_inputs(vector, candidate_norm, sign, epsilon)
            expected_norm = (vector.astype(np.float64)/np.sqrt(np.mean(vector.astype(np.float64)**2)+epsilon)*original_norm).astype(np.float32)
            expected = dense(expected_norm, sign)
            ne, te = nmse(normalized, expected_norm), nmse(actual, expected)
            result['cases'].append({'kind': 'head-input', 'fixture': protocol['fixtures'][i],
                                    'norm_nmse': ne, 'transform_nmse': te,
                                    'pass_gate': max(ne, te) <= 1e-7})
            transformed.append(actual)
            reference.append(expected)
        actual_logits = logits(weights, packed['output.weight'], transformed)
        expected_logits = np.empty_like(actual_logits, dtype=np.float64)
        size = 64*row_bytes
        weight_bits = 0
        for row in range(0, VOCAB, 64):
            original.seek(table['output.weight']['absolute_offset']+row*row_bytes)
            matrix = source_decode(original.read(size))
            weights.seek(packed['output.weight']['offset']+(row//64)*size)
            candidate = decode_tile(weights.read(size), codec)
            weight_bits += int(np.count_nonzero(candidate.view('<u4') != matrix.view('<u4')))
            expected_logits[:, row:row+64] = np.asarray(reference, dtype=np.float64) @ matrix.astype(np.float64).T
        for i in range(len(hidden)):
            error = nmse(actual_logits[i], expected_logits[i])
            ids, expected_ids = topk(actual_logits[i]), topk(expected_logits[i].astype(np.float32))
            result['cases'].append({'kind': 'full-vocabulary-head', 'fixture': protocol['fixtures'][i],
                'rows': VOCAB, 'weight_decode_bit_mismatches': weight_bits, 'nmse': error,
                'top10_ids': ids, 'reference_top10_ids': expected_ids,
                'pass_gate': weight_bits == 0 and error <= 1e-7 and ids == expected_ids})
        wrong_block = nmse(transformed[0], dense(
            (hidden[0].astype(np.float64)/np.sqrt(np.mean(hidden[0].astype(np.float64)**2)+epsilon)*original_norm).astype(np.float32), sign, block=512))
        wrong_scale = nmse(actual_logits[0].astype(np.float64)*1.001, expected_logits[0])
        wrong_row = int(np.count_nonzero(decoded[0].view('<u4') != decoded[1].view('<u4')))
        try:
            logits(weights, packed['token_embd.weight'], transformed)
        except ValueError:
            alias_rejected = True
        else:
            alias_rejected = False
        result['negative_controls'] = [
            {'kind': 'wrong_512_block', 'nmse': wrong_block, 'rejected': wrong_block > 1e-7},
            {'kind': 'wrong_scale', 'nmse': wrong_scale, 'rejected': wrong_scale > 1e-7},
            {'kind': 'wrong_token_row', 'bit_mismatches': wrong_row, 'rejected': wrong_row > 0},
            {'kind': 'tied_head_alias', 'rejected': alias_rejected}]
    result['status'] = 'pass' if (mismatch == 0 and all(case['pass_gate'] for case in result['cases'])
                                  and all(case['rejected'] for case in result['negative_controls'])) else 'fail'
    save()
    print(json.dumps({'codec': codec, 'status': result['status'], 'cases': len(result['cases']),
                      'full_head_weight_bit_mismatches': weight_bits}))
    return 0 if result['status'] == 'pass' else 10


if __name__ == '__main__':
    raise SystemExit(main())
