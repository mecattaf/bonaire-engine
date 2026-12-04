#!/usr/bin/env python3
"""Prepare reversible weight payloads without declaring a runnable model.

This is deliberately separate from build_package.py: no graph/provider/device
gate is bypassed, and the result cannot be loaded as BNR-MODEL-IDX-1. Published
codecs and values are retained. The source GGUF is reconstructible byte for byte,
including its tokenizer metadata, alignment gaps and trailing bytes.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from packages.gguf_inventory import Header
from packages.build_package import tensor_action
from packages.build_descriptor import descriptor as derive_descriptor
from references.ptq_codec import repack_numpy, unpack_numpy
from references.maple_codec import repack_numpy as maple_repack, unpack_numpy as maple_unpack

FORMAT = 'BONAIRE-PREPARED-WEIGHTS-1'
INDEX_FORMAT = 'BNR-WEIGHT-IDX-1'
CHUNK = 8 << 20
HEADER_LIMIT = 32 << 20
MANIFEST_LIMIT = 1 << 20
INDEX_LIMIT = 64 << 20
PAYLOADS = ('weights.bin', 'weights.index.json', 'source.header.bin', 'source.padding.bin')
TOOL_FILES = ('packages/prepare_weights.py', 'packages/gguf_inventory.py',
              'packages/build_package.py', 'packages/build_descriptor.py',
              'engines/qwen35/conventions.py', 'tools/compile/pkrn.py',
              'references/ptq_codec.py', 'references/maple_codec.py')


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def identity_digest(value):
    # Match the existing descriptor/provider pipeline's canonical identity.
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def digest_file(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        while chunk := f.read(CHUNK):
            h.update(chunk)
    return h.hexdigest()


def file_record(path):
    return {'bytes': path.stat().st_size, 'sha256': digest_file(path)}


def source_closure():
    return {name: digest_file(ROOT / name) for name in TOOL_FILES}


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'duplicate JSON field: {key}')
        result[key] = value
    return result


def load_json(path, limit):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > limit:
        raise ValueError('metadata is not a bounded regular file')
    with path.open('rb') as f:
        data = f.read(limit + 1)
    if len(data) > limit:
        raise ValueError('metadata exceeds its size bound')
    value = json.loads(data, object_pairs_hook=unique_object)
    if not isinstance(value, dict):
        raise ValueError('metadata root must be an object')
    return value


def extent(offset, size, total):
    if (type(offset) is not int or type(size) is not int or offset < 0 or size <= 0
            or offset > total or size > total - offset):
        raise ValueError('invalid or out-of-bounds payload extent')


def read_exact(file, size):
    if type(size) is not int or size < 0 or size > HEADER_LIMIT:
        raise ValueError('unbounded/negative read')
    data = file.read(size)
    if len(data) != size:
        raise ValueError('truncated prepared/source payload')
    return data


def copy_extent(source, offset, size, destination, digest=None):
    source.seek(offset)
    h = hashlib.sha256()
    left = size
    while left:
        raw = read_exact(source, min(CHUNK, left))
        destination.write(raw)
        h.update(raw)
        if digest is not None:
            digest.update(raw)
        left -= len(raw)
    return h.hexdigest()


def hash_extent(source, offset, size, digest):
    source.seek(offset)
    h = hashlib.sha256()
    left = size
    while left:
        raw = read_exact(source, min(CHUNK, left))
        h.update(raw)
        digest.update(raw)
        left -= len(raw)
    return h.hexdigest()


def import_action(tensor, descriptor):
    if descriptor is None:
        return {'kind': 'source_order', 'permutation': None}
    # Reject inconsistent or enormous head metadata before the existing helper
    # materializes a row map. Shape arithmetic itself allocates no row list.
    nk, nv = descriptor['linear_key_heads'], descriptor['linear_value_heads']
    hk, hd = descriptor['linear_key_dim'], descriptor['linear_value_dim']
    if any(type(n) is not int or n <= 0 for n in (nk, nv, hk, hd)):
        raise ValueError('invalid convention head dimensions')
    stem = tensor['name'].split('.', 2)[2] if tensor['name'].startswith('blk.') else tensor['name']
    if nk != nv and stem in ('attn_qkv.weight', 'ssm_conv1d.weight', 'attn_gate.weight',
                             'ssm_alpha.weight', 'ssm_beta.weight', 'ssm_a', 'ssm_dt.bias'):
        expected = (2 * nk * hk + nv * hd if stem in ('attn_qkv.weight', 'ssm_conv1d.weight')
                    else nv * hd if stem == 'attn_gate.weight' else nv)
        if expected != tensor['dims'][-1] or expected > 1 << 20:
            raise ValueError('convention row map differs from tensor shape or exceeds bound')
    action = tensor_action(tensor, descriptor)
    if action['kind'].startswith('unimplemented'):
        raise ValueError('descriptor requires an unimplemented convention import')
    return action


def export(source, tensor, descriptor, destination):
    """Use at most one 64-row PTQ tile plus one bounded copy buffer."""
    pad = (-destination.tell()) % 256
    destination.write(bytes(pad))
    begin = destination.tell()
    action = import_action(tensor, descriptor)
    permutation = action['permutation']
    codec, dims = tensor['codec'], tensor['dims']
    if codec in ('PTQ1_0', 'TQ1_0'):
        block, block_bytes = (128, 28) if codec == 'PTQ1_0' else (256, 54)
        columns, rows = dims[0], 1
        for dim in dims[1:]:
            rows *= dim
        if len(dims) < 2 or columns % block or rows % 64:
            raise ValueError('ternary preparation requires complete 64-row/block-column tiles')
        if codec == 'PTQ1_0' and len(dims) != 2:
            raise ValueError('Prism PTQ supports only qualified two-dimensional tensors')
        if codec == 'TQ1_0' and descriptor is not None:
            raise ValueError('Maple TQ1 cannot use a qwen35 convention descriptor')
        row_bytes = columns // block * block_bytes
        if 64 * row_bytes > CHUNK:
            raise ValueError('ternary tile exceeds bounded staging budget')
        pack, unpack = (repack_numpy, unpack_numpy) if codec == 'PTQ1_0' else (maple_repack, maple_unpack)
    source_hash = hashlib.sha256()
    source.seek(tensor['absolute_offset'])
    remaining = tensor['bytes']
    while remaining:
        raw = read_exact(source, min(CHUNK, remaining))
        source_hash.update(raw)
        remaining -= len(raw)
    packed_hash = hashlib.sha256()
    if codec in ('PTQ1_0', 'TQ1_0'):
        for start in range(0, rows, 64):
            indices = range(start, start + 64) if permutation is None else permutation[start:start + 64]
            parts = []
            for row in indices:
                source.seek(tensor['absolute_offset'] + row * row_bytes)
                parts.append(read_exact(source, row_bytes))
            raw = b''.join(parts)
            packed = pack(raw, 64, columns)
            if unpack(packed, 64, columns) != raw:
                raise ValueError('ternary preparation does not invert exactly')
            destination.write(packed)
            packed_hash.update(packed)
        layout = ('t1p-tile64-block128-word7-lane64' if codec == 'PTQ1_0'
                  else 'maple-tq1-t1i-tile64-qs-qh-scale')
    elif permutation is not None:
        # A convention import is only established for F32 and PTQ here. Other
        # codecs remain unchanged in generic source-order preparation.
        if codec != 'F32':
            raise ValueError('row convention import for this codec is not implemented')
        rows = dims[-1]
        row_bytes = tensor['bytes'] // rows
        for row in permutation:
            source.seek(tensor['absolute_offset'] + row * row_bytes)
            raw = read_exact(source, row_bytes)
            destination.write(raw)
            packed_hash.update(raw)
        layout = 'row-major-f32'
    else:
        source.seek(tensor['absolute_offset'])
        left = tensor['bytes']
        while left:
            raw = read_exact(source, min(CHUNK, left))
            destination.write(raw)
            packed_hash.update(raw)
            left -= len(raw)
        layout = 'source-ggml-blocks'
    if destination.tell() - begin != tensor['bytes']:
        raise ValueError('preparation unexpectedly changes tensor size')
    return {'name': tensor['name'], 'dims': dims, 'codec': codec,
            'ggml_type': tensor['ggml_type'], 'source_offset': tensor['absolute_offset'],
            'offset': begin, 'bytes': tensor['bytes'], 'layout': layout,
            'import_action': action['kind'], 'row_permutation': permutation,
            'source_sha256': source_hash.hexdigest(), 'packed_sha256': packed_hash.hexdigest()}


def restored_tensor(weights, record, scratch_parent):
    """Restore original tensor bytes to a temporary file, independent of source."""
    restored = tempfile.TemporaryFile(dir=scratch_parent)
    weights.seek(record['offset'])
    permutation = record['row_permutation']
    if record['layout'] in ('t1p-tile64-block128-word7-lane64', 'maple-tq1-t1i-tile64-qs-qh-scale'):
        columns, rows = record['dims'][0], 1
        for dim in record['dims'][1:]:
            rows *= dim
        is_ptq = record['layout'] == 't1p-tile64-block128-word7-lane64'
        row_bytes = columns // (128 if is_ptq else 256) * (28 if is_ptq else 54)
        if 64 * row_bytes > CHUNK:
            raise ValueError('ternary inverse tile exceeds bounded staging budget')
        inverse = unpack_numpy if is_ptq else maple_unpack
        for start in range(0, rows, 64):
            raw = inverse(read_exact(weights, 64 * row_bytes), 64, columns)
            if permutation is None:
                restored.write(raw)
            else:
                for lane in range(64):
                    restored.seek(permutation[start + lane] * row_bytes)
                    restored.write(raw[lane * row_bytes:(lane + 1) * row_bytes])
    elif permutation is not None:
        rows = record['dims'][-1]
        row_bytes = record['bytes'] // rows
        for row in permutation:
            restored.seek(row * row_bytes)
            restored.write(read_exact(weights, row_bytes))
    elif record['layout'] == 'source-ggml-blocks':
        copy_extent(weights, record['offset'], record['bytes'], restored)
    else:
        raise ValueError('unknown prepared layout')
    if restored.seek(0, 2) != record['bytes']:
        raise ValueError('inverse tensor size differs')
    restored.seek(0)
    return restored


def verify(directory):
    """Hash payloads and reconstruct the exact source digest; no GPU access."""
    directory = Path(directory)
    manifest_path = directory / 'manifest.json'
    manifest = load_json(manifest_path, MANIFEST_LIMIT)
    if (manifest.get('format') != FORMAT or type(manifest.get('schema_version')) is not int
            or manifest.get('schema_version') != 1
            or manifest.get('inference_supported') is not False
            or manifest.get('contains_weights') is not True
            or manifest.get('state') != 'prepared'
            or set(manifest.get('files', {})) != set(PAYLOADS)):
        raise ValueError('invalid preparation manifest or readiness claim')
    if not isinstance(manifest.get('package'), str) or not re.fullmatch(r'[a-z0-9][a-z0-9._-]{0,95}', manifest['package']):
        raise ValueError('invalid package identity')
    for name in PAYLOADS:
        path = directory / name
        if path.is_symlink() or file_record(path) != manifest['files'][name]:
            raise ValueError(f'{name}: payload identity differs')
    index = load_json(directory / 'weights.index.json', INDEX_LIMIT)
    if (index.get('format') != INDEX_FORMAT or type(index.get('schema_version')) is not int
            or index.get('schema_version') != 1
            or index.get('source') != manifest['source']):
        raise ValueError('invalid preparation index/source binding')
    if (not isinstance(index.get('tensors'), list) or not isinstance(index.get('source_gaps'), list)
            or len(index['tensors']) > 100000 or len(index['source_gaps']) > len(index['tensors']) + 1):
        raise ValueError('invalid prepared tensor/gap tables')
    source_digest = hashlib.sha256()
    cursor = 0
    passed = 0
    with ((directory / 'weights.bin').open('rb') as weights,
          (directory / 'source.header.bin').open('rb') as header,
          (directory / 'source.padding.bin').open('rb') as padding):
        header_bytes = header.read(HEADER_LIMIT + 1)
        if len(header_bytes) > HEADER_LIMIT:
            raise ValueError('unbounded source header')
        # Parsing the archived header independently verifies every source span,
        # codec, shape and tensor name, rather than trusting the supplied index.
        inv = Header(header_bytes).inventory(manifest['source']['published_file_bytes'])
        if inv['data_offset'] != len(header_bytes):
            raise ValueError('archived header has an invalid extent')
        if inv['tensor_count'] <= 0 or manifest['files']['weights.bin']['bytes'] <= 0:
            raise ValueError('prepared weights require a nonempty tensor set')
        if index.get('source_header_sha256') != inv['header_sha256']:
            raise ValueError('declared source header identity differs')
        descriptor = index.get('descriptor')
        if descriptor is None:
            if index.get('descriptor_sha256') is not None or index.get('conventions') is not None:
                raise ValueError('unbound model convention claim')
        else:
            if not isinstance(descriptor, dict) or identity_digest(descriptor) != index.get('descriptor_sha256'):
                raise ValueError('descriptor identity differs')
            anchors = ('repo', 'revision', 'file', 'published_sha256', 'published_file_bytes')
            if {k: descriptor['source'][k] for k in anchors} != manifest['source']:
                raise ValueError('descriptor source differs')
            inv['source'] = descriptor['source']
            if (derive_descriptor(inv, descriptor['package']) != descriptor
                    or descriptor['conventions'] != index.get('conventions')):
                raise ValueError('descriptor/conventions do not derive from archived source')
        original = {t['name']: t for t in inv['tensors']}
        if len(original) != len(index['tensors']) or len({t['name'] for t in index['tensors']}) != len(original):
            raise ValueError('prepared tensor set differs from archived source')
        packed_cursor = 0
        for record in index['tensors']:
            extent(record['offset'], record['bytes'], manifest['files']['weights.bin']['bytes'])
        for record in sorted(index['tensors'], key=lambda t: t['offset']):
            if (record['offset'] % 256 or record['offset'] < packed_cursor
                    or record['offset'] - packed_cursor >= 256):
                raise ValueError('prepared tensors overlap or have invalid alignment gaps')
            weights.seek(packed_cursor)
            if any(read_exact(weights, record['offset'] - packed_cursor)):
                raise ValueError('prepared alignment padding must be zero')
            packed_cursor = record['offset'] + record['bytes']
        if packed_cursor != manifest['files']['weights.bin']['bytes']:
            raise ValueError('prepared weights have unreferenced trailing bytes')
        padding_cursor = 0
        for gap in index['source_gaps']:
            extent(gap['offset'], gap['bytes'], manifest['files']['source.padding.bin']['bytes'])
            extent(gap['source_offset'], gap['bytes'], manifest['source']['published_file_bytes'])
            if gap['offset'] != padding_cursor:
                raise ValueError('source padding extents overlap or are incomplete')
            padding_cursor += gap['bytes']
        if padding_cursor != manifest['files']['source.padding.bin']['bytes']:
            raise ValueError('source padding has unreferenced bytes')
        source_digest.update(header_bytes)
        cursor = len(header_bytes)
        gaps = iter(index['source_gaps'])
        gap = next(gaps, None)
        for record in sorted(index['tensors'], key=lambda t: t['source_offset']):
            tensor = original.get(record['name'])
            if tensor is None or any(record[k] != tensor[v] for k, v in
                                     [('source_offset', 'absolute_offset'), ('bytes', 'bytes'),
                                      ('dims', 'dims'), ('codec', 'codec'), ('ggml_type', 'ggml_type')]):
                raise ValueError('prepared tensor metadata differs from archived source')
            action = import_action(tensor, descriptor)
            if record.get('import_action') != action['kind'] or record.get('row_permutation') != action['permutation']:
                raise ValueError('tensor convention import differs from the bound descriptor')
            expected_layout = ('t1p-tile64-block128-word7-lane64' if tensor['codec'] == 'PTQ1_0'
                               else 'maple-tq1-t1i-tile64-qs-qh-scale' if tensor['codec'] == 'TQ1_0'
                               else 'row-major-f32' if action['permutation'] is not None and tensor['codec'] == 'F32'
                               else 'source-ggml-blocks')
            if record.get('layout') != expected_layout:
                raise ValueError('prepared layout does not match codec/import contract')
            if gap is not None and gap['source_offset'] == cursor:
                if hash_extent(padding, gap['offset'], gap['bytes'], source_digest) != gap['sha256']:
                    raise ValueError('source padding identity differs')
                cursor += gap['bytes']
                gap = next(gaps, None)
            if cursor != record['source_offset']:
                raise ValueError('source extents are not complete and disjoint')
            permutation = record['row_permutation']
            if permutation is not None and sorted(permutation) != list(range(record['dims'][-1])):
                raise ValueError('row import is not a bijection')
            weights.seek(record['offset'])
            packed = hashlib.sha256()
            left = record['bytes']
            while left:
                raw = read_exact(weights, min(CHUNK, left))
                packed.update(raw)
                left -= len(raw)
            if packed.hexdigest() != record['packed_sha256']:
                raise ValueError('packed tensor identity differs')
            with restored_tensor(weights, record, directory.parent) as restored:
                restored_digest = hashlib.sha256()
                while raw := restored.read(CHUNK):
                    source_digest.update(raw)
                    restored_digest.update(raw)
                if restored_digest.hexdigest() != record['source_sha256']:
                    raise ValueError('tensor inverse differs from source identity')
            cursor += record['bytes']
            passed += 1
        if gap is not None:
            if gap['source_offset'] != cursor:
                raise ValueError('invalid trailing source padding')
            if hash_extent(padding, gap['offset'], gap['bytes'], source_digest) != gap['sha256']:
                raise ValueError('trailing source padding identity differs')
            cursor += gap['bytes']
            if next(gaps, None) is not None:
                raise ValueError('unused source gap entries')
    source = manifest['source']
    reconstruction = {'bytes': cursor, 'sha256': source_digest.hexdigest(), 'byte_exact': True}
    if cursor != source['published_file_bytes'] or reconstruction['sha256'] != source['published_sha256']:
        raise ValueError('reconstructed GGUF differs from pinned published source')
    return {'schema_version': 1, 'format': 'BONAIRE-PREPARED-WEIGHTS-RECEIPT-1',
            'artifact_format': FORMAT, 'package': manifest['package'],
            'state': 'prepared', 'status': 'pass', 'contains_weights': True,
            'inference_supported': False, 'manifest_sha256': digest_file(manifest_path),
            'source': source, 'source_reconstruction': reconstruction,
            'source_whole_file_digest_verified': True,
            'tensor_count': passed, 'files': manifest['files'],
            'tool_sources': manifest.get('tool_sources', {}),
            'qualification': 'offline-byte-reconstruction; no device or inference evidence'}


def prepare(source, inventory, output, package, descriptor=None):
    if source_closure() != LOADED_TOOL_SOURCES:
        raise ValueError('preparation source changed after loading the converter')
    source, output = Path(source).resolve(), Path(output).resolve()
    if output.is_relative_to(ROOT) or output.exists():
        raise ValueError('output must be new and outside the source checkout')
    if not re.fullmatch(r'[a-z0-9][a-z0-9._-]{0,95}', package):
        raise ValueError('invalid package identity')
    inventory_identity = inventory['source']
    identity = {key: inventory_identity[key] for key in
                ('repo', 'revision', 'file', 'published_sha256', 'published_file_bytes')}
    if (not re.fullmatch(r'[0-9a-f]{40}', identity['revision'])
            or not re.fullmatch(r'[0-9a-f]{64}', identity['published_sha256'])
            or source.stat().st_size != identity['published_file_bytes']
            or digest_file(source) != identity['published_sha256']):
        raise ValueError('source differs from pinned whole-file identity')
    with source.open('rb') as f:
        header_data = f.read(HEADER_LIMIT)
    actual = Header(header_data).inventory(source.stat().st_size)
    if actual['header_sha256'] != inventory['header_sha256'] or actual['tensors'] != inventory['tensors']:
        raise ValueError('inventory does not match actual source tensor table')
    if descriptor is not None and (descriptor['source'] != inventory_identity
                                   or descriptor['source_header_sha256'] != actual['header_sha256']):
        raise ValueError('descriptor does not match source inventory')
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=output.name + '.preparing-', dir=output.parent))
    (staging / 'source.header.bin').write_bytes(header_data[:actual['data_offset']])
    records, gaps = [], []
    with source.open('rb') as f, (staging / 'weights.bin').open('wb') as weights, (staging / 'source.padding.bin').open('wb') as padding:
        cursor = actual['data_offset']
        for tensor in sorted(actual['tensors'], key=lambda t: t['absolute_offset']):
            gap_size = tensor['absolute_offset'] - cursor
            if gap_size:
                offset = padding.tell()
                digest = copy_extent(f, cursor, gap_size, padding)
                gaps.append({'source_offset': cursor, 'offset': offset, 'bytes': gap_size, 'sha256': digest})
            records.append(export(f, tensor, descriptor, weights))
            cursor = tensor['absolute_offset'] + tensor['bytes']
        if cursor < source.stat().st_size:
            offset = padding.tell()
            digest = copy_extent(f, cursor, source.stat().st_size - cursor, padding)
            gaps.append({'source_offset': cursor, 'offset': offset,
                         'bytes': source.stat().st_size - cursor, 'sha256': digest})
        weights.flush()
        os.fsync(weights.fileno())
        padding.flush()
        os.fsync(padding.fileno())
    index = {'schema_version': 1, 'format': INDEX_FORMAT, 'source': identity,
             'source_header_sha256': actual['header_sha256'], 'tensors': records, 'source_gaps': gaps,
             'descriptor_sha256': identity_digest(descriptor) if descriptor else None,
             'descriptor': descriptor,
             'conventions': descriptor['conventions'] if descriptor else None}
    (staging / 'weights.index.json').write_bytes(canonical(index))
    manifest = {'schema_version': 1, 'format': FORMAT, 'package': package, 'state': 'prepared',
                'contains_weights': True, 'inference_supported': False, 'source': identity,
                'files': {name: file_record(staging / name) for name in PAYLOADS},
                'blockers': ['executable graph and provider coverage are not qualified by preparation',
                             'tokenizer/template runtime integration is not qualified by retained header bytes',
                             'whole-model numerical and actual-console gates remain required'],
                'qualification': 'reversible preparation only; not BNR-MODEL-IDX-1'}
    if source_closure() != LOADED_TOOL_SOURCES:
        raise ValueError('preparation source changed during the conversion; output remains unpublished')
    manifest['tool_sources'] = dict(LOADED_TOOL_SOURCES)
    import numpy as np
    manifest['preparation_runtime'] = {'python': sys.version, 'numpy': np.__version__}
    (staging / 'manifest.json').write_bytes(canonical(manifest))
    receipt = verify(staging)
    (staging / 'verification.json').write_bytes(canonical(receipt))
    os.rename(staging, output)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='operation', required=True)
    p = commands.add_parser('prepare')
    p.add_argument('--source', required=True, type=Path)
    p.add_argument('--inventory', required=True, type=Path)
    p.add_argument('--descriptor', type=Path)
    p.add_argument('--package', required=True)
    p.add_argument('--output', required=True, type=Path)
    v = commands.add_parser('verify')
    v.add_argument('directory', type=Path)
    args = parser.parse_args()
    try:
        if args.operation == 'prepare':
            receipt = prepare(args.source, load_json(args.inventory, INDEX_LIMIT), args.output,
                              args.package, load_json(args.descriptor, INDEX_LIMIT) if args.descriptor else None)
        else:
            receipt = verify(args.directory)
        print(json.dumps(receipt, sort_keys=True))
    except (ValueError, KeyError, OSError) as exc:
        parser.exit(20, f'prepare_weights: {exc}\n')


LOADED_TOOL_SOURCES = source_closure()


if __name__ == '__main__':
    main()
