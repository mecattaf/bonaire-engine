#!/usr/bin/env python3
"""Freeze independent Rust-tokenizers/Jinja2 expectations before native runs.

The base BPE strings/merges are checked against the actual GGUF. Its incomplete
added-token policy is configured from the authoritative GGUF token types using
the Rust library's native serialized configuration. Source assets stay intact.
Unused GGUF rows remain outside this reference's text-encoding vocabulary.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys
import tokenizers
from tokenizers import Tokenizer
import jinja2
from jinja2.sandbox import ImmutableSandboxedEnvironment

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from packages.gguf_inventory import Header
from references.tokenizer_assets import bounded, unique, read_source, sha

SOURCE_SNAPSHOT = {str(path): sha(path.read_bytes()) for path in
    (Path(__file__), ROOT / 'references/tokenizer_assets.py', ROOT / 'packages/gguf_inventory.py')}


def unchanged_sources():
    if SOURCE_SNAPSHOT != {name: sha(Path(name).read_bytes()) for name in SOURCE_SNAPSHOT}:
        raise ValueError('independent reference code changed after loading')


class FullHeader(Header):
    def value(self, typ, **kwargs):
        if typ == 9:
            element, count = self.read('I'), self.read('Q')
            if count > 1 << 24 or element == 9:
                raise ValueError('invalid metadata array')
            return [self.value(element) for _ in range(count)]
        return super().value(typ, **kwargs)


def configured_backend(base, metadata):
    tokens, types = metadata['tokenizer.ggml.tokens'], metadata['tokenizer.ggml.token_type']
    vocab = base['model']['vocab']
    regular = {text: ident for ident, text in enumerate(tokens) if types[ident] == 1}
    if vocab != regular:
        raise ValueError('base BPE vocabulary differs from actual GGUF')
    merges = [' '.join(x) if isinstance(x, list) else x for x in base['model']['merges']]
    if merges != metadata['tokenizer.ggml.merges']:
        raise ValueError('base BPE merges differ from actual GGUF')
    configured = copy.deepcopy(base)
    # This qualifies the published GGUF/Prism contract, not the unmodified HF
    # pipeline. Pinned qwen35 BPE passes raw text to unicode_regex_split and
    # applies no NFC step. Preserve that distinction explicitly in evidence.
    configured['normalizer'] = None
    configured['added_tokens'] = [dict(id=i, content=text, single_word=False,
        lstrip=False, rstrip=False, normalized=False, special=types[i] == 3)
        for i, text in enumerate(tokens) if types[i] in (3, 4)]
    backend = Tokenizer.from_str(json.dumps(configured, ensure_ascii=False))
    if any(backend.token_to_id(t['content']) != t['id'] for t in configured['added_tokens']):
        raise ValueError('Rust added-token IDs do not preserve GGUF identity')
    if backend.get_vocab_size() != 248077:
        raise ValueError('the qualified Bonsai active encoding vocabulary must contain 248077 IDs')
    return backend, configured


def encode(backend, text, parse_special):
    # Native API: true splits registered special/control strings into BPE text.
    # User-defined non-special added tokens remain active in both modes.
    backend.encode_special_tokens = not parse_special
    result = backend.encode(text, add_special_tokens=False)
    return dict(ids=result.ids,
                decoded_bytes_hex=backend.decode(result.ids, skip_special_tokens=False).encode().hex())


def render(template, item):
    env = ImmutableSandboxedEnvironment(trim_blocks=True, lstrip_blocks=True,
        extensions=['jinja2.ext.loopcontrols'])
    def fail(message):
        raise ValueError(message)
    env.globals['raise_exception'] = fail
    # Text-only fixtures never call tojson; this preserves JSON values if used
    # during future separately qualified fixtures without invoking a service.
    env.filters['tojson'] = lambda x, **kw: json.dumps(x, ensure_ascii=False, **kw)
    values = dict(messages=item['messages'], tools=[], add_generation_prompt=item.get('add_generation_prompt', True),
                  bos_token='<|endoftext|>', eos_token='<|im_end|>')
    if 'enable_thinking' in item:
        values['enable_thinking'] = item['enable_thinking']
    return env.from_string(template).render(**values)


def main():
    unchanged_sources()
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('inventory', 'header', 'base_tokenizer', 'wrong_base_template', 'cases', 'output'):
        p.add_argument('--' + arg.replace('_', '-'), type=Path, required=True)
    args = p.parse_args()
    _, template_raw, identity = read_source(args.inventory, args.header)
    metadata = FullHeader(bounded(args.header, 32 << 20)).inventory()['metadata']
    base_raw = bounded(args.base_tokenizer, 32 << 20)
    base = json.loads(base_raw, object_pairs_hook=unique)
    cases_raw = bounded(args.cases, 1 << 20)
    cases = json.loads(cases_raw, object_pairs_hook=unique)
    backend, configured = configured_backend(base, metadata)
    template = template_raw.decode()
    result = dict(schema_version=1, protocol=cases['protocol'], cases_sha256=sha(cases_raw),
        source=identity, base_tokenizer_sha256=sha(base_raw), template_utf8_sha256=sha(template_raw),
        source_tool_sha256=sha(Path(__file__).read_bytes()), tokenizers_version=tokenizers.__version__,
        jinja2_version=jinja2.__version__, reference_model_execution=False,
        source_base_normalizer=base['normalizer'], reference_normalizer=None,
        normalization_contract='Prism43 qwen35 byte-preserving BPE; not unmodified HF pipeline parity',
        normalization_source='https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama-vocab.cpp#L647',
        reference_added_token_policy='GGUF type3=control/special, type4=user-defined, type5=unused/not recognized',
        source_base_assets_modified=False, configured_active_vocab_size=backend.get_vocab_size(),
        unused_gguf_rows=metadata['tokenizer.ggml.token_type'].count(5),
        configured_backend_sha256=sha(json.dumps(configured, sort_keys=True, ensure_ascii=False).encode()),
        token_cases=[], chat_cases=[], negative_controls=[])
    for item in cases['token_cases']:
        result['token_cases'].append(dict(name=item['name'], **encode(backend, item['text'], item['parse_special'])))
    for item in cases['chat_cases']:
        try:
            rendered = render(template, item)
            result['chat_cases'].append(dict(name=item['name'], error=False,
                rendered_utf8=rendered, tokens=encode(backend, rendered, True)))
        except (ValueError, jinja2.TemplateError):
            result['chat_cases'].append(dict(name=item['name'], error=True))
    raw_backend = Tokenizer.from_str(base_raw.decode())
    raw_differences = [item['name'] for item, expected in zip(cases['token_cases'], result['token_cases'])
        if encode(raw_backend, item['text'], item['parse_special'])['ids'] != expected['ids']]
    result['negative_controls'].append(dict(kind='unconfigured-base-tokenizer',
        differing_cases=raw_differences, rejected=bool(raw_differences)))
    missing = copy.deepcopy(base)
    del missing['model']['vocab'][next(iter(missing['model']['vocab']))]
    try:
        configured_backend(missing, metadata)
        rejected = False
    except ValueError:
        rejected = True
    result['negative_controls'].append(dict(kind='missing-regular-BPE-vocabulary-entry', rejected=rejected))
    wrong = copy.deepcopy(configured)
    regex = wrong['pre_tokenizer']['pretokenizers'][0]['pattern']['Regex']
    wrong['pre_tokenizer']['pretokenizers'][0]['pattern']['Regex'] = regex.replace('\\p{M}', '')
    wrong_backend = Tokenizer.from_str(json.dumps(wrong))
    combining = next(item for item in cases['token_cases'] if item['name'] == 'combining-special-false')
    wrong_combining = encode(wrong_backend, combining['text'], False)['ids']
    correct_combining = encode(backend, combining['text'], False)['ids']
    result['negative_controls'].append(dict(kind='Qwen2-style-regex-without-combining-marks',
        rejected=wrong_combining != correct_combining, actual_ids=correct_combining, wrong_ids=wrong_combining))
    nfc = copy.deepcopy(configured)
    nfc['normalizer'] = {'type': 'NFC'}
    nfc_backend = Tokenizer.from_str(json.dumps(nfc))
    nfc_ids = encode(nfc_backend, combining['text'], False)['ids']
    result['negative_controls'].append(dict(kind='unexpected-NFC-pre-normalization',
        rejected=nfc_ids != correct_combining, actual_ids=correct_combining, wrong_ids=nfc_ids))
    default_case = next(item for item in cases['chat_cases'] if item['name'] == 'thinking-default')
    wrong_template = bounded(args.wrong_base_template, 1 << 20).decode()
    result['negative_controls'].append(dict(kind='base2B-default-thinking-off-template',
        wrong_template_sha256=sha(wrong_template.encode()),
        rejected=render(wrong_template, default_case) != render(template, default_case)))
    if not all(item['rejected'] for item in result['negative_controls']):
        raise ValueError('fixture corpus failed a required known-wrong negative control')
    if any(item.get('error', False) != case.get('expect_error', False)
           for item, case in zip(result['chat_cases'], cases['chat_cases'])):
        raise ValueError('independent template rejection behavior differs from protocol')
    if args.output.exists():
        raise ValueError('freeze into a new expected-results file')
    unchanged_sources()
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False) + '\n')
    print(json.dumps({'token_cases': len(result['token_cases']), 'chat_cases': len(result['chat_cases']),
                      'negative_controls': len(result['negative_controls'])}))


if __name__ == '__main__':
    main()
