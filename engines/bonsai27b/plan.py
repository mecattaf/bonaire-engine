"""Source-bound Bonsai 2.5 27B graph bindings and capacity plans.

This is offline planning, not an executable model package or inference proof.
The existing prepared formats/codecs and runtime's placement contracts are
retained. A streaming plan describes required work; it does not authorize it.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from packages.gguf_inventory import Header
from packages.build_descriptor import descriptor
from packages.build_package import tensor_action

MIB = 1 << 20
SOURCE_REPO = 'prism-ml/Ternary-Bonsai-2.5-27B-GGUF'
SOURCE_REVISION = '28a7093cc25bc151cc2b284c5570f12ce343fdcf'
VARIANTS = {
    'PTQ1_0': ('Ternary-Bonsai-2.5-27B-PTQ1_0.gguf', 5993834848,
               '929560ec9d37cf3cadd4b00cc87b51c570082a628dd830b4692dc0b2ed18dbbe',
               '8e7e84c6dddd30fbf4517170228e3cc12fbf9f5d97663e77d73cc6dc141c0751'),
    'PQ2_0': ('Ternary-Bonsai-2.5-27B-PQ2_0.gguf', 7253354848,
              '103a11c94324029d8bae3f8152f30bba414730064cfb77438f8589db72e1aa85',
              '329a068d23a7be40aca403d75a8ae15ae71c34b2cef0030138b8ccfb7bf1d776'),
}
LIVE_MAP = {'memtotal': 7260979200, 'gtt': 3623415808, 'vram': 1055588352,
            'os_reserve': 432 * MIB, 'vram_reserve': 64 * MIB}


def pages(value):
    return (value + 4095) // 4096 * 4096


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def validate_inventory(inventory):
    """Reject wrong 9B dimensions, missing/full-head aliases and codec changes."""
    source = inventory['source']
    matching = [codec for codec, (name, size, sha, header) in VARIANTS.items()
                if (source.get('file'), source.get('published_file_bytes'),
                    source.get('published_sha256'), inventory.get('header_sha256')) ==
                   (name, size, sha, header)]
    if (source.get('repo') != SOURCE_REPO or source.get('revision') != SOURCE_REVISION
            or len(matching) != 1):
        raise ValueError('exact published 27B source/header identity required')
    codec = matching[0]
    m = inventory['metadata']
    expected = {'general.architecture': 'qwen35', 'qwen35.block_count': 64,
                'qwen35.embedding_length': 5120, 'qwen35.feed_forward_length': 17408,
                'qwen35.attention.head_count': 24, 'qwen35.attention.head_count_kv': 4,
                'qwen35.attention.key_length': 256, 'qwen35.attention.value_length': 256,
                'qwen35.ssm.conv_kernel': 4, 'qwen35.ssm.state_size': 128,
                'qwen35.ssm.group_count': 16, 'qwen35.ssm.time_step_rank': 48,
                'qwen35.ssm.inner_size': 6144, 'qwen35.full_attention_interval': 4,
                'qwen35.rope.dimension_count': 64, 'prism.hadamard.block_size': 1024,
                'prism.hadamard.version': 1, 'prism.hadamard.sign_widths': [5120, 6144, 17408],
                'prism.hadamard.gdn_v_grouped': True,
                'prism.hadamard.sign_mode': 'explicit',
                'prism.hadamard.inverse_weight_names': ['token_embd.weight']}
    if any(type(m.get(k)) is not type(v) or m[k] != v for k, v in expected.items()):
        raise ValueError('published 27B graph/transform dimensions changed')
    signs = m.get('prism.hadamard.sign_values')
    if (not isinstance(signs, list) or len(signs) != 28672
            or any(type(s) is not int or s not in (-1, 1) for s in signs)):
        raise ValueError('complete exact 27B Hadamard signs required')
    tensors = inventory['tensors']
    table = {t['name']: t for t in tensors}
    if len(table) != len(tensors):
        raise ValueError('duplicate tensor name')
    shapes = {'output.weight': ([5120, 248320], codec),
              'token_embd.weight': ([5120, 248320], codec),
              'output_norm.weight': ([5120], 'F32')}
    for layer in range(64):
        shared = {'attn_norm.weight': ([5120], 'F32'),
                  'post_attention_norm.weight': ([5120], 'F32'),
                  'ffn_down.weight': ([17408, 5120], codec),
                  'ffn_gate.weight': ([5120, 17408], codec),
                  'ffn_up.weight': ([5120, 17408], codec)}
        if layer % 4 == 3:
            shared.update({'attn_q.weight': ([5120, 12288], codec),
                           'attn_k.weight': ([5120, 1024], codec),
                           'attn_v.weight': ([5120, 1024], codec),
                           'attn_output.weight': ([6144, 5120], codec),
                           'attn_q_norm.weight': ([256], 'F32'),
                           'attn_k_norm.weight': ([256], 'F32')})
        else:
            shared.update({'attn_gate.weight': ([5120, 6144], codec),
                           'attn_qkv.weight': ([5120, 10240], codec),
                           'ssm_a': ([48], 'F32'), 'ssm_dt.bias': ([48], 'F32'),
                           'ssm_alpha.weight': ([5120, 48], 'F32'),
                           'ssm_beta.weight': ([5120, 48], 'F32'),
                           'ssm_conv1d.weight': ([4, 10240], 'F32'),
                           'ssm_norm.weight': ([128], 'F32'),
                           'ssm_out.weight': ([6144, 5120], codec)})
        shapes.update({f'blk.{layer}.{name}': value for name, value in shared.items()})
    if set(table) != set(shapes):
        raise ValueError('27B tensor set is incomplete, aliased or has extra model layers')
    for name, (shape, expected_codec) in shapes.items():
        t = table[name]
        if t['dims'] != shape or t['codec'] != expected_codec:
            raise ValueError(f'{name}: published shape/codec changed')
        elements = 1
        for dim in shape:
            elements *= dim
        size = elements * 4 if expected_codec == 'F32' else elements // 128 * (28 if codec == 'PTQ1_0' else 34)
        if type(t['bytes']) is not int or t['bytes'] != size:
            raise ValueError(f'{name}: published tensor byte extent changed')
    return table, codec


def bind_header(inventory, archive_header):
    table, codec = validate_inventory(inventory)
    if len(archive_header) > 32 << 20:
        raise ValueError('bounded archived source header required')
    if hashlib.sha256(archive_header).hexdigest() != inventory['header_sha256']:
        raise ValueError('archived header SHA differs from published 27B source')
    actual = Header(archive_header).inventory(inventory['source']['published_file_bytes'])
    for key in ('metadata', 'tensors', 'header_sha256', 'data_offset'):
        if inventory[key] != actual[key]:
            raise ValueError('inventory differs from its actual archived GGUF header')
    return table, codec


def graph_bindings(inventory):
    table, codec = validate_inventory(inventory)
    desc = descriptor(inventory, 'bonsai-2.5-27b')
    layers = []
    for layer, kind in enumerate(desc['layer_types']):
        tensors = [t for name, t in table.items() if name.startswith(f'blk.{layer}.')]
        bindings = [{'name': t['name'], 'dims': t['dims'], 'codec': t['codec'],
                     'source_offset': t['absolute_offset'], 'bytes': t['bytes'],
                     'required_import_action': tensor_action(t, desc)['kind']} for t in tensors]
        layers.append({'layer': layer, 'kind': kind,
                       'alpha_beta_input': 'unsigned_unrotated_norm' if kind == 'deltanet' else None,
                       'state_dtype': 'f32' if kind == 'deltanet' else 'f16-kv',
                       'tensor_bindings': bindings})
    return {'format': 'BONAIRE-BONSAI27B-GRAPH-BINDINGS-1', 'codec': codec,
            'descriptor': desc, 'descriptor_sha256': digest(desc), 'layers': layers,
            'vocabulary_rows': 248320, 'hadamard_block': 1024,
            'inference_supported': False, 'console_qualified': False,
            'boundary': 'typed source tensor binding; no graph kernel emission or numerical execution'}


def capacity(inventory, *, context=16384, tile_bytes=64*MIB, device_map=None):
    table, codec = validate_inventory(inventory)
    if type(context) is not int or context != 16384:
        raise ValueError('this 27B plan freezes the required 16K context floor')
    if type(tile_bytes) is not int or not MIB <= tile_bytes <= 256*MIB or tile_bytes % 4096:
        raise ValueError('bounded page-aligned [1,256]MiB weight tile required')
    live = dict(LIVE_MAP if device_map is None else device_map)
    if (set(live) != set(LIVE_MAP) or any(type(v) is not int or v <= 0 for v in live.values())
            or live['os_reserve'] < 432*MIB or live['vram_reserve'] < 64*MIB
            or live['vram_reserve'] >= live['vram']):
        raise ValueError('explicit positive map and preserved OS/VRAM reserves required')
    weights = sum(t['bytes'] for t in table.values())
    # The current prepared container aligns every tensor start to 256 bytes.
    cursor = 0
    for t in inventory['tensors']:
        cursor = (cursor + 255) // 256 * 256 + t['bytes']
    prepared_bank = pages(cursor)
    kv_layer = 4 * 256 * context * 2 * 2
    kv = 16 * kv_layer
    recurrent = 48 * 48 * 128 * 128 * 4
    conv = 48 * 10240 * 3 * 4
    workspace = 60*MIB
    aux = 8*MIB
    host_staging = 64*MIB
    host_metadata = 32*MIB
    persistent = kv + recurrent + conv + workspace + aux
    usable_vram = live['vram'] - live['vram_reserve']
    # Whole per-attention-layer KV allocations can use existing domain-aware
    # BO bindings. No compressed caches, context reduction or extra GPU exists.
    vram_kv_layers = min(16, usable_vram // kv_layer)
    vram_bytes = vram_kv_layers * kv_layer
    all_resident_gtt = prepared_bank + persistent - vram_bytes
    stream_gtt = persistent - vram_bytes + 2*tile_bytes
    stream_host = prepared_bank + host_staging + host_metadata
    stream_memtotal_use = stream_gtt + stream_host + live['os_reserve']
    file_gtt = stream_gtt
    file_host = host_staging + host_metadata
    file_memtotal_use = file_gtt + file_host + live['os_reserve']
    return {'schema_version': 1, 'model': 'bonsai-2.5-27b', 'codec': codec,
            'context_cap': context, 'kv_dtype': 'f16', 'state_dtype': 'f32',
            'weights_payload_bytes': weights, 'prepared_host_bank_bytes': prepared_bank,
            'kv_bytes': kv, 'deltanet_state_bytes': recurrent, 'conv_state_bytes': conv,
            'workspace_including_code_args_bytes': workspace, 'runtime_aux_bytes': aux,
            'host_metadata_control_bytes': host_metadata,
            'map': live, 'vram_kv_layers': vram_kv_layers, 'vram_package_bytes': vram_bytes,
            'all_gpu_resident': {'gtt_bytes': all_resident_gtt,
                'gtt_margin_bytes': live['gtt']-all_resident_gtt,
                'host_staging_control_bytes': host_staging+host_metadata,
                'memtotal_use_with_os_bytes': all_resident_gtt+host_staging+host_metadata+live['os_reserve'],
                'physical_margin_bytes': live['memtotal']-(all_resident_gtt+host_staging+host_metadata+live['os_reserve']),
                'fits': all_resident_gtt <= live['gtt'] and all_resident_gtt+host_staging+host_metadata+live['os_reserve'] <= live['memtotal'],
                'implemented': False},
            'host_bank_streaming': {'tile_bytes': tile_bytes, 'tile_slots': 2,
                'gtt_bytes': stream_gtt, 'host_bytes': stream_host,
                'memtotal_use_with_os_bytes': stream_memtotal_use,
                'physical_margin_bytes': live['memtotal']-stream_memtotal_use,
                'fits_capacity_only': stream_gtt <= live['gtt'] and stream_memtotal_use <= live['memtotal'],
                'implemented': False, 'performance_measured': False},
            'file_backed_streaming': {'tile_bytes': tile_bytes, 'tile_slots': 2,
                'gtt_bytes': file_gtt, 'host_bytes': file_host,
                'memtotal_use_with_os_bytes': file_memtotal_use,
                'physical_margin_bytes': live['memtotal']-file_memtotal_use,
                'fits_capacity_only': file_gtt <= live['gtt'] and file_memtotal_use <= live['memtotal'],
                'implemented': False, 'performance_measured': False,
                'required_contract': 'bounded file/page-cache residency, tiled kernel bindings and GPU checksum before every reused slot'},
            'inference_supported': False, 'console_qualified': False,
            'precision_changed': False, 'model_split_across_devices': False,
            'boundary': 'capacity arithmetic only; real allocation, transport, tiling and numerical proofs remain required'}


def native_gtt_candidate(inventory):
    """An explicit arithmetic hypothesis; never writes kernel parameters."""
    hypothetical = dict(LIVE_MAP)
    hypothetical['gtt'] = 6 << 30
    return {'schema_version': 1, 'scenario': 'hypothetical-attended-native-ttm-pages-limit',
            'parameter': 'ttm.pages_limit', 'candidate_pages_4k': (6 << 30)//4096,
            'assumed_usable_gtt_bytes': 6 << 30,
            'running_kernel_source_revision': 'd70956c5002f1872343eaffd3276ba11b0a229cb',
            'requires_attended_boot_and_actual_usable_map_requery': True,
            'live_configuration_changed': False, 'console_qualified': False,
            'caveat': 'Parameter size is not a measured usable GTT size; GART reservations, MemAvailable floors, other kernel allocations and actual runtime admission still apply.',
            'capacity_plan': capacity(inventory, device_map=hypothetical)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--inventory', type=Path, required=True)
    p.add_argument('--header', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    inv = json.loads(a.inventory.read_text())
    with a.header.open('rb') as f:
        bind_header(inv, f.read((32 << 20)+1))
    a.out.mkdir(parents=True, exist_ok=False)
    for name, value in [('graph.json', graph_bindings(inv)), ('capacity.json', capacity(inv)),
                        ('native-gtt6g-capacity.json', native_gtt_candidate(inv))]:
        (a.out/name).write_text(json.dumps(value, indent=2)+'\n')
    print(json.dumps(capacity(inv)))


if __name__ == '__main__':
    main()
