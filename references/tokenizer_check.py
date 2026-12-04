#!/usr/bin/env python3
"""CPU qualification fixture for exact native tokenizer components and chat.

Run inside the declared runtime isolation wrapper. This invokes only the
pinned vocabulary-only fixture and native tokenizer CLI; no inference server
or model-evaluation path is used.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from references.tokenizer_assets import bounded, unique, sha

TOOLS = ('references/tokenizer_check.py', 'references/tokenizer_assets.py',
         'references/tokenizer_native_fixture.cpp', 'references/tokenizer_reference.py',
         'references/tokenizer_cases.json', 'packages/gguf_inventory.py')
SOURCE_SNAPSHOT = {name: sha((ROOT / name).read_bytes()) for name in TOOLS}
NEGATIVE_KINDS = {'unconfigured-base-tokenizer', 'missing-regular-BPE-vocabulary-entry',
                  'Qwen2-style-regex-without-combining-marks', 'unexpected-NFC-pre-normalization',
                  'base2B-default-thinking-off-template'}


def file_sha(path):
    result = hashlib.sha256()
    with Path(path).open('rb') as file:
        while raw := file.read(8 << 20):
            result.update(raw)
    return result.hexdigest()


def load(path):
    return json.loads(bounded(path, 8 << 20), object_pairs_hook=unique)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('assets', 'expected', 'protocol', 'native', 'cli', 'native_build', 'output'):
        p.add_argument('--' + arg.replace('_', '-'), type=Path, required=True)
    p.add_argument('--original', type=Path, action='append', required=True)
    args = p.parse_args()
    protocol, expected, build = load(args.protocol), load(args.expected), load(args.native_build)
    tools = {name: file_sha(ROOT / name) for name in TOOLS}
    if tools != SOURCE_SNAPSHOT:
        raise ValueError('qualification source changed after loading')
    if protocol['tools'] != tools or protocol['protocol'] != 'BONAIRE-TOKENIZER-CPU-1':
        raise ValueError('qualification sources differ from the frozen protocol')
    if (file_sha(args.expected) != protocol['expected_sha256']
            or file_sha(args.native_build) != protocol['native_build_sha256']
            or expected['cases_sha256'] != tools['references/tokenizer_cases.json']):
        raise ValueError('reference or native build identity differs')
    negatives = expected['negative_controls']
    if (protocol.get('required_negative_controls') != len(NEGATIVE_KINDS)
            or len(negatives) != len(NEGATIVE_KINDS)
            or {item['kind'] for item in negatives} != NEGATIVE_KINDS
            or any(item.get('rejected') is not True for item in negatives)):
        raise ValueError('all five named wrong-pipeline controls must reject')
    if (file_sha(args.native) != build['files']['native-fixture']['sha256']
            or file_sha(args.cli) != build['files']['llama-tokenize']['sha256']
            or build['native_fixture_source_sha256'] != tools['references/tokenizer_native_fixture.cpp']
            or build['revision'] != '43f31f400c66dd44ce52a044119db77c271fed06'
            or not build['source_worktree_clean']):
        raise ValueError('native binary/source binding differs')
    for option in ('GGML_CUDA', 'GGML_HIP', 'GGML_VULKAN', 'GGML_METAL', 'GGML_SYCL', 'GGML_OPENCL'):
        if build['cmake_options'][option] != 'OFF':
            raise ValueError('qualification requires CPU-only native libraries')
    if any(build['cmake_options'][key] != value for key, value in
           {'GGML_AVAILABLE_BACKENDS': 'ggml-cpu', 'GGML_BACKEND_DL': 'OFF', 'GGML_CPU': 'ON'}.items()):
        raise ValueError('native backend registration differs from the CPU-only contract')
    for name, record in build['files'].items():
        if name == 'native-fixture':
            path = args.native
        else:
            path = args.cli.parent / name
        if path.stat().st_size != record['bytes'] or file_sha(path) != record['sha256']:
            raise ValueError('native dependency bytes changed after the recorded build')
    shared = {name: (args.cli.parent / name).resolve(strict=True)
              for name in build['files'] if name.startswith('lib') and '.so.' in name}
    for name, target in shared.items():
        stem, version = name.split('.so.', 1)
        soname = args.cli.parent / f'{stem}.so.{version.split(".")[0]}'
        if soname.resolve(strict=True) != target:
            raise ValueError('loader-facing SONAME does not resolve to the hashed library')
    for path in args.cli.parent.glob('lib*.so*'):
        if path.resolve(strict=True) not in shared.values():
            raise ValueError('unrecorded shared library target in the fixture loader path')
    manifest_path = args.assets / 'manifest.json'
    manifest = load(manifest_path)
    if (file_sha(manifest_path) != protocol['asset_manifest_sha256']
            or manifest['format'] != 'BONAIRE-TOKENIZER-ASSETS-1'
            or manifest['inference_supported'] is not False
            or manifest['contains_model_weights'] is not False or manifest['native_tensor_count'] != 0
            or manifest['source_tool_sha256'] != tools['references/tokenizer_assets.py']):
        raise ValueError('unexpected tokenizer preparation artifact')
    if (expected['source_tool_sha256'] != tools['references/tokenizer_reference.py']
            or manifest['header_parser_sha256'] != tools['packages/gguf_inventory.py']
            or [item['source'] for item in manifest['sources']] != protocol['sources']
            or expected['source']['source'] != protocol['sources'][0]
            or expected['source']['source_header_sha256'] != manifest['sources'][0]['source_header_sha256']
            or expected['source']['inventory_sha256'] != manifest['sources'][0]['inventory_sha256']
            or expected['template_utf8_sha256'] != manifest['tokenizer_template_utf8_sha256']
            or expected['template_utf8_sha256'] != manifest['files']['chat_template.jinja']['sha256']):
        raise ValueError('nested reference/source/parser/template identities differ')
    for name, record in manifest['files'].items():
        relative = Path(name)
        if relative.is_absolute() or '..' in relative.parts:
            raise ValueError('unsafe component path')
        path = args.assets / relative
        if path.stat().st_size != record['bytes'] or file_sha(path) != record['sha256']:
            raise ValueError('tokenizer component bytes changed')
    if len(args.original) != len(protocol['sources']):
        raise ValueError('each pinned original model is required')
    for path, source in zip(args.original, protocol['sources']):
        if path.stat().st_size != source['published_file_bytes'] or file_sha(path) != source['published_sha256']:
            raise ValueError('actual original model file differs')
    if args.output.exists():
        raise ValueError('qualification output must be a new directory')
    args.output.mkdir(parents=True)
    result = dict(schema_version=1, protocol=protocol['protocol'], protocol_sha256=file_sha(args.protocol),
        expected_sha256=protocol['expected_sha256'], native_build_sha256=protocol['native_build_sha256'],
        asset_manifest_sha256=protocol['asset_manifest_sha256'], source_tools=tools,
        sources=protocol['sources'], inference_supported=False, console_qualified=False,
        contains_model_execution=False,
        coverage={'token_text_fixtures': 25, 'text_chat_fixtures': 8, 'tools': False,
                  'multimodal': False, 'prompt_part_input_origin_preservation': False,
                  'Rust_active_rows': 248077, 'GGUF_unused_rows_outside_Rust_encoding': 243},
        cases=[], negative_controls=expected['negative_controls'], runs=[])
    cases_path = ROOT / 'references/tokenizer_cases.json'
    corpus = load(cases_path)
    probe = next(x for x in corpus['token_cases'] if x['name'] == 'japanese-special-true')
    probe_expected = next(x for x in expected['token_cases'] if x['name'] == probe['name'])['ids']
    inputs = [('component', args.assets / 'tokenizer.gguf')] + [(f'original-{i}', p) for i, p in enumerate(args.original)]
    first = None
    environment = {k: v for k, v in os.environ.items() if not k.startswith('LLAMA_ARG_') and k != 'HF_TOKEN'}
    # Bind loaded dependencies to the checked build rather than a caller's lab
    # library path. This is fixture process configuration, not a global change.
    environment['LD_LIBRARY_PATH'] = str(args.cli.parent)
    environment.pop('LD_PRELOAD', None)
    for name, path in inputs:
        native_output = args.output / f'{name}.json'
        command = [str(args.native), str(path), str(cases_path),
                   str(args.assets / 'chat_template.jinja'), str(native_output)]
        start = time.monotonic()
        completed = subprocess.run(command, env=environment, capture_output=True, timeout=120)
        (args.output / f'{name}.stdout.log').write_bytes(completed.stdout)
        (args.output / f'{name}.stderr.log').write_bytes(completed.stderr)
        result['runs'].append(dict(input=name, command=command, exit_code=completed.returncode,
                                   elapsed_seconds=time.monotonic()-start))
        if completed.returncode:
            result['cases'].append(dict(input=name, kind='native-fixture-exit', pass_gate=False))
            continue
        got = load(native_output)
        result['cases'].append(dict(input=name, kind='native-no-model-execution',
            pass_gate=(got['vocab_only'] is True and got['load_mode'] == 'none'
                and got['context_created'] is False and got['contains_model_execution'] is False
                and got['source_file_mapping_present'] is False
                and got['cpu_backend_devices'] == ['CPU'] and got['vocabulary_size'] == 248320)))
        if first is None:
            first = got
        result['cases'].append(dict(input=name, kind='original-component-complete-result-identity', pass_gate=got == first))
        by_name = {item['name']: item for item in got['token_cases']}
        for item, source_case in zip(expected['token_cases'], corpus['token_cases']):
            actual = by_name.get(item['name'], {})
            result['cases'].append(dict(input=name, kind='tokenization', fixture=item['name'],
                pass_gate=(actual.get('ids') == item['ids']
                    and actual.get('decoded_bytes_hex') == item['decoded_bytes_hex']
                    and actual.get('decoded_bytes_hex') == source_case['text'].encode().hex()
                    and ''.join(actual.get('piece_bytes_hex', [])) == actual.get('decoded_bytes_hex'))))
        by_name = {item['name']: item for item in got['chat_cases']}
        for item in expected['chat_cases']:
            actual = by_name.get(item['name'], {})
            passed = actual.get('error') == item['error']
            if not item['error']:
                passed = (passed and actual.get('rendered_utf8') == item['rendered_utf8']
                    and actual.get('tokens', {}).get('ids') == item['tokens']['ids']
                    and actual.get('tokens', {}).get('decoded_bytes_hex') == item['tokens']['decoded_bytes_hex'])
            result['cases'].append(dict(input=name, kind='common-Jinja-chat', fixture=item['name'], pass_gate=passed))
        cli_command = [str(args.cli), '-m', str(path), '--load-mode', 'none', '--offline',
                       '--ids', '--no-bos', '--no-escape', '--stdin']
        cli = subprocess.run(cli_command, input=probe['text'].encode(), env=environment,
                             capture_output=True, timeout=120)
        (args.output / f'{name}.cli.stdout.log').write_bytes(cli.stdout)
        (args.output / f'{name}.cli.stderr.log').write_bytes(cli.stderr)
        try:
            ids = json.loads(cli.stdout)
        except (ValueError, UnicodeError):
            ids = None
        result['cases'].append(dict(input=name, kind='native-CLI', command=cli_command,
            pass_gate=cli.returncode == 0 and ids == probe_expected))
    if tools != {name: file_sha(ROOT / name) for name in TOOLS}:
        raise ValueError('qualification code changed during execution')
    result['eog_ids'] = first['eog_ids'] if first else None
    result['files'] = {path.name: dict(bytes=path.stat().st_size, sha256=file_sha(path))
                       for path in sorted(args.output.iterdir()) if path.is_file()}
    result['status'] = 'pass' if (len(result['cases']) == protocol['expected_case_count']
        and all(item['pass_gate'] for item in result['cases'])
        and all(item['rejected'] for item in result['negative_controls'])) else 'fail'
    (args.output / 'receipt.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'status': result['status'], 'cases': len(result['cases']),
                      'failed': [x for x in result['cases'] if not x['pass_gate']]}))
    return 0 if result['status'] == 'pass' else 10


if __name__ == '__main__':
    raise SystemExit(main())
