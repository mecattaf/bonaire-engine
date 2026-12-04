#!/usr/bin/env python3
"""Reproduce the two prepared-header comparisons used by MODEL-ROADMAP.md."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from packages.gguf_inventory import Header


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--prepared-root', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    wanted = {'<|endoftext|>', '<|im_start|>', '<|im_end|>', '<think>', '</think>',
              '<|fim_suffix|>', '<|fim_prefix|>', '<|fim_middle|>', '<|vision_start|>',
              '<|vision_end|>', '<|image_pad|>', '<|video_pad|>'}
    result = {'schema_version': 1, 'protocol_sha256': sha(Path(__file__)),
              'scope': 'Archived GGUF metadata and calculated components only; no model execution or console capacity proof',
              'models': {}}
    for package, filename in [('ternary-bonsai-2-2b-ptq', 'bonsai-2b-ptq'),
                              ('ternary-bonsai-2-9b-ptq', 'bonsai-9b')]:
        prepared = args.prepared_root / package
        inventory_path = ROOT / f'packages/inventories/{filename}.json'
        inv = json.loads(inventory_path.read_text())
        with (prepared / 'source.header.bin').open('rb') as file:
            data = file.read((32 << 20) + 1)
        if len(data) > 32 << 20:
            raise ValueError('bounded source header required')
        actual = Header(data).inventory(inv['source']['published_file_bytes'])
        for key in ('metadata', 'tensors', 'header_sha256', 'data_offset'):
            if inv[key] != actual[key]:
                raise ValueError('archived header and pinned inventory differ')
        h = Header(data)
        if h.read('4s') != b'GGUF':
            raise ValueError('source is not GGUF')
        version, nt, nk = h.read('I'), h.read('Q'), h.read('Q')
        selected = {}
        for _ in range(nk):
            key, typ = h.string(), h.read('I')
            if key == 'tokenizer.ggml.tokens':
                if typ != 9 or h.read('I') != 8:
                    raise ValueError('token array is not string metadata')
                count = h.read('Q')
                for token in range(count):
                    value = h.string()
                    if value in wanted:
                        selected[value] = token
            else:
                h.value(typ, retain=False)
        m = inv['metadata']
        tokenizer = {k: v for k, v in m.items() if k.startswith('tokenizer.') and k != 'tokenizer.chat_template'}
        tokenizer.update(template_utf8_sha256=hashlib.sha256(m['tokenizer.chat_template'].encode()).hexdigest(),
                         template_characters=len(m['tokenizer.chat_template']), selected_tokens=selected)
        n = m['qwen35.block_count']; attention = n // 4; recurrent = n - attention
        nk = m['qwen35.ssm.group_count']; nv = m['qwen35.ssm.time_step_rank']
        hk = m['qwen35.ssm.state_size']; hv = m['qwen35.ssm.inner_size'] // nv
        result['models'][package] = {
            'inventory': str(inventory_path.relative_to(ROOT)), 'inventory_sha256': sha(inventory_path),
            'source': {k: inv['source'][k] for k in ('repo', 'revision', 'file', 'published_sha256', 'published_file_bytes')},
            'archived_header_sha256': hashlib.sha256(data).hexdigest(),
            'prepared_manifest_sha256': sha(prepared / 'manifest.json'), 'tokenizer': tokenizer,
            'calculated_components_bytes': {
                'context': 16384, 'aligned256_weight_tensors': sum((t['bytes']+255)//256*256 for t in inv['tensors']),
                'kv_f16': attention * m['qwen35.attention.head_count_kv'] * 256 * 16384 * 2 * 2,
                'recurrent_f32': recurrent * nv * hk * hv * 4,
                'conv_history_f32': recurrent * (2*nk*hk + nv*hv) * 3 * 4,
                'excluded': ['workspace', 'code', 'arguments', 'readback', 'allocator maps',
                             'host tokenizer and text', 'OS', 'snapshots', 'load transients']}}
    a, b = result['models'].values()
    result['tokenizer_metadata_equal'] = a['tokenizer'] == b['tokenizer']
    if not result['tokenizer_metadata_equal']:
        raise ValueError('the two tokenizer identities differ')
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'tokenizer_metadata_equal': True, 'selected_tokens': a['tokenizer']['selected_tokens']}))


if __name__ == '__main__':
    main()
