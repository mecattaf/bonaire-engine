#!/usr/bin/env python3
"""Preserve exact GGUF vocabulary records as a zero-tensor native component.

This does not adapt a base tokenizer, create model weights, or establish model
inference. It copies tokenizer records verbatim from measured source headers.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from packages.gguf_inventory import Header


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def bounded(path, limit):
    with Path(path).open('rb') as file:
        raw = file.read(limit + 1)
    if len(raw) > limit:
        raise ValueError('input exceeds the bounded metadata policy')
    return raw


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate JSON field')
        result[key] = value
    return result


SOURCE_SNAPSHOT = {str(path): sha(path.read_bytes()) for path in
                   (Path(__file__), ROOT / 'packages/gguf_inventory.py')}


def unchanged_sources():
    if SOURCE_SNAPSHOT != {name: sha(Path(name).read_bytes()) for name in SOURCE_SNAPSHOT}:
        raise ValueError('tokenizer preparation source changed after loading')


def read_source(inventory_path, header_path):
    inventory = json.loads(bounded(inventory_path, 64 << 20), object_pairs_hook=unique)
    source = inventory['source']
    if (type(source['published_file_bytes']) is not int or source['published_file_bytes'] <= 0
            or not re.fullmatch('[0-9a-f]{40}', source['revision'])
            or not re.fullmatch('[0-9a-f]{64}', source['published_sha256'])):
        raise ValueError('immutable published source identity required')
    raw = bounded(header_path, 32 << 20)
    actual = Header(raw).inventory(source['published_file_bytes'])
    for key in ('metadata', 'tensors', 'header_sha256', 'data_offset'):
        if actual[key] != inventory[key]:
            raise ValueError('archived source header differs from the measured inventory')
    if len(raw) != actual['data_offset']:
        raise ValueError('exact archived header including original alignment required')
    h = Header(raw)
    magic, version, tensors, count = h.read('4s'), h.read('I'), h.read('Q'), h.read('Q')
    records, template = {}, None
    for _ in range(count):
        start = h.pos
        key, typ = h.string(), h.read('I')
        value = h.value(typ, retain=False)
        if key == 'general.architecture' or key.startswith('tokenizer.'):
            records[key] = raw[start:h.pos]
        if key == 'tokenizer.chat_template':
            template = value
    if (magic != b'GGUF' or version != 3 or not tensors or not isinstance(template, str)
            or actual['metadata'].get('tokenizer.ggml.model') != 'gpt2'
            or actual['metadata'].get('tokenizer.ggml.pre') != 'qwen35'):
        raise ValueError('this component requires the measured Qwen35 GGUF3 tokenizer')
    identity = {key: source[key] for key in ('repo', 'revision', 'file',
                                           'published_sha256', 'published_file_bytes')}
    return records, template.encode('utf-8'), dict(source=identity,
        source_header_sha256=sha(raw), inventory_sha256=sha(bounded(inventory_path, 64 << 20)),
        source_header_verified=True,
        source_header_verification_scope='exact archived header versus measured inventory',
        original_weight_file_verified_by_this_tool=False)


def prepare(inputs, output, documents=()):
    unchanged_sources()
    output = Path(output)
    if output.exists() or not inputs or len(documents) not in (0, len(inputs)):
        raise ValueError('new output directory and matched optional document roots required')
    sources, first_records, first_template = [], None, None
    for inventory, header in inputs:
        records, template, identity = read_source(inventory, header)
        if first_records is None:
            first_records, first_template = records, template
        elif records != first_records or template != first_template:
            raise ValueError('tokenizer record bytes differ; sources need separate components')
        sources.append(identity)
    native = struct.pack('<4sIQQ', b'GGUF', 3, 0, len(first_records))
    native += b''.join(first_records[name] for name in sorted(first_records))
    native += b'\0' * (-len(native) % 32)
    parsed = Header(native).inventory(len(native))
    if parsed['tensor_count'] != 0:
        raise ValueError('native tokenizer component unexpectedly contains weights')
    files = {'tokenizer.gguf': native, 'chat_template.jinja': first_template}
    doc_files, licence_sources = {}, []
    for i, directory in enumerate(documents):
        directory = Path(directory)
        record_raw = bounded(directory / 'source-documents.json', 1 << 20)
        record = json.loads(record_raw, object_pairs_hook=unique)
        prefix = f'source-documents/source-{i}'
        doc_files[prefix + '/source-documents.json'] = record_raw
        for name, evidence in record['documents'].items():
            if Path(name).name != name or name in ('.', '..'):
                raise ValueError('source documentation path must be a basename')
            if any(evidence[k] != sources[i]['source'][k] for k in ('repo', 'revision')):
                raise ValueError('source documents belong to another checkpoint')
            raw = bounded(directory / name, 1 << 20)
            if len(raw) != evidence['bytes'] or sha(raw) != evidence['sha256']:
                raise ValueError('source document bytes differ from their pin')
            doc_files[prefix + '/' + name] = raw
            if name == 'LICENSE.model.txt' and raw.strip():
                licence_sources.append(dict(source_index=i, file=prefix + '/' + name,
                                             bytes=len(raw), sha256=sha(raw)))
    files.update(doc_files)
    manifest = dict(format='BONAIRE-TOKENIZER-ASSETS-1', schema_version=1,
        state='prepared', contains_model_weights=False, inference_supported=False,
        console_qualified=False, native_format='GGUF', native_tensor_count=0,
        sources=sources, source_records_copied_verbatim=True,
        metadata_record_sha256={k: sha(v) for k, v in sorted(first_records.items())},
        tokenizer_metadata={k: v for k, v in parsed['metadata'].items() if k != 'tokenizer.chat_template'},
        tokenizer_template_utf8_sha256=sha(first_template),
        source_tool_sha256=sha(Path(__file__).read_bytes()),
        header_parser_sha256=sha((ROOT / 'packages/gguf_inventory.py').read_bytes()),
        license_material_attached=bool(documents) and len(licence_sources) == len(sources),
        license_material_sources=licence_sources,
        files={name: dict(bytes=len(raw), sha256=sha(raw)) for name, raw in sorted(files.items())})
    unchanged_sources()
    output.mkdir(parents=True)
    try:
        for name, raw in files.items():
            path = output / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        (output / 'manifest.json').write_text(json.dumps(manifest, indent=2, sort_keys=True) + '\n')
    except BaseException:
        shutil.rmtree(output)
        raise
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', nargs=2, action='append', metavar=('INVENTORY', 'HEADER'), required=True)
    parser.add_argument('--documents', action='append', default=[])
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    manifest = prepare(args.source, args.output, args.documents)
    print(json.dumps({'format': manifest['format'], 'sources': len(manifest['sources']),
                      'tokenizer': manifest['files']['tokenizer.gguf'], 'inference_supported': False}))


if __name__ == '__main__':
    main()
