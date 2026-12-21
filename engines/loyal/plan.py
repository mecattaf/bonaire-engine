"""Offline single-CUH-1003A capacity and exact cold-start LRU replay.

A trace contains one JSON array per token. Each token has 40 layers in
execution order, each containing eight distinct local expert IDs in dispatch
order. No routes are inferred from prompts. Counts cover routed experts only.
"""
import argparse
from collections import OrderedDict
import hashlib
import json
from pathlib import Path

# LoyalAI/Pack-of-Pups v2 (Apache-2.0), published metadata and file lengths.
REVISION = '0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66'
METADATA = {
    'pack.json': '048334d6b7a723d9db3a65e4144795882855d3b39f3005f2f40fb781df437520',
    'config.json': '14f1a7430d1af641c545ad54bff3c0541994dc5a8061cd58245ff6f484a0b1ba',
}
LAYERS, EXPERTS, TOP_K = 40, 256, 8
CONTEXT = 16384
# Two projections (gate+up and down), each trit, scale and step plane
# separately aligned to 256 bytes. One contiguous read per prepared slot.
SLOT = 419584 + 209920 + 24576 + 196608
SHARED = 1033011616 + 1806824480 + 58710536  # embeddings, shared, small
INPUT_ROW = 2048 + 16 * 2
INPUT_TABLE = 248320 * INPUT_ROW
LOOKUP = 128 * 34500773
MIB = 1 << 20
# 2026-12-04 query-only console receipt and mixed placement used by Q4S.
MEMTOTAL, GTT, VRAM = 7260979200, 3623415808, 1055588352
VRAM_PREFIX = 896 * MIB
LINK_BPS = 1_000_000_000
REFERENCE_TPS = 24.780024  # prior Q4S non-MTP measurement, comparison only


def pages(size):
    return (size + 4095) // 4096 * 4096


def capacity(stream_input):
    # The 10 full-attention layers retain all K and V elements. Reserve a
    # full FP16 index key per token without relying on index compression.
    allocations = {
        'dense_files': pages(SHARED - (INPUT_TABLE if stream_input else 0)),
        'kv_f16': 10 * CONTEXT * 2 * 256 * 2 * 2,
        'index_keys_f16': 10 * CONTEXT * 128 * 2,
        'delta_state_f32': 30 * 32 * 128 * 128 * 4,
        'conv_state_f32': 30 * (2 * 16 + 32) * 128 * 3 * 4,
        'ple_conv_state_f32': 8192 * (4 - 1) * 3 * 4,  # PLE dilation = ngram_size
        'workspace': 60 * MIB,
        'runtime_aux': 8 * MIB,
    }
    # The VRAM prefix holds dense weights. GTT is backed by Linux RAM,
    # so those same bytes cannot be counted again as host cache space.
    fixed_gtt = sum(allocations.values()) - VRAM_PREFIX
    host_reserves = {'os': 432 * MIB, 'staging': 64 * MIB, 'metadata': 32 * MIB}
    gpu_slots = (GTT - fixed_gtt) // SLOT
    gtt_used = fixed_gtt + pages(gpu_slots * SLOT)
    host_free = MEMTOTAL - sum(host_reserves.values()) - gtt_used
    host_slots = host_free // SLOT
    if VRAM_PREFIX + 64 * MIB > VRAM or gpu_slots < TOP_K or host_slots < 0:
        raise ValueError('fixed state and minimum working set exceed console budget')
    return {
        'input_embedding': 'file-backed rows' if stream_input else 'resident',
        'input_row_bytes_if_fetched': INPUT_ROW if stream_input else 0,
        'lm_head_resident': True,
        'gpu_fixed_bytes': allocations,
        'vram_prefix_bytes': VRAM_PREFIX,
        'host_reserve_bytes': host_reserves,
        'gtt_used_bytes': gtt_used,
        'gpu_slots': gpu_slots,
        'exclusive_host_slots': host_slots,
        'host_cache_bytes': pages(host_slots * SLOT),
        'all_experts_fit_in_memory': gpu_slots + host_slots >= LAYERS * EXPERTS,
        'all_experts_gtt_deficit_bytes': fixed_gtt + LAYERS * EXPERTS * SLOT - GTT,
    }


def _touch(cache, limit, key):
    if key in cache:
        cache.move_to_end(key)
        return True
    if limit:
        if len(cache) == limit:
            cache.popitem(last=False)
        cache[key] = None
    return False


def replay(tokens, plans):
    """Simulate a GPU LRU with evictions demoted to an exclusive host LRU.

    The first G references in the LRU stack are in GPU memory. The next H
    are host-only. Two stack prefixes give exact hits without scanning slots.
    """
    sizes = {size for p in plans for size in
             (p['gpu_slots'], p['gpu_slots'] + p['exclusive_host_slots'])}
    if not sizes or any(type(n) is not int or n < 0 for n in sizes):
        raise ValueError('expected nonnegative cache capacities')
    caches = {n: OrderedDict() for n in sizes}
    misses = dict.fromkeys(sizes, 0)
    count = 0
    for count, token in enumerate(tokens, 1):
        if count > CONTEXT or not isinstance(token, list) or len(token) != LAYERS:
            raise ValueError(f'token {count}: expected 40 layers within a 16K trace')
        for layer, ids in enumerate(token):
            if (not isinstance(ids, list) or len(ids) != TOP_K
                    or any(type(i) is not int or not 0 <= i < EXPERTS for i in ids)
                    or len(set(ids)) != TOP_K):
                raise ValueError(f'token {count} layer {layer}: expected 8 distinct IDs in [0,255]')
            for expert in ids:
                key = layer * EXPERTS + expert
                for n, cache in caches.items():
                    if not _touch(cache, n, key):
                        misses[n] += 1
    if not count:
        raise ValueError('empty routing trace')
    requests = count * LAYERS * TOP_K
    for p in plans:
        loads = misses[p['gpu_slots']]
        reads = misses[p['gpu_slots'] + p['exclusive_host_slots']]
        p['trace'] = {
            'tokens': count, 'requests': requests, 'gpu_hits': requests - loads,
            'host_hits': loads - reads, 'file_reads': reads,
            'gpu_fill_bytes': loads * SLOT, 'file_bytes': reads * SLOT,
            'file_bytes_per_token': reads * SLOT / count,
            'expert_only_link_seconds_floor': reads * SLOT * 8 / LINK_BPS,
        }


def report(tokens=None, metadata_dir=None):
    if metadata_dir is not None:
        for name, digest in METADATA.items():
            if hashlib.sha256((metadata_dir / name).read_bytes()).hexdigest() != digest:
                raise ValueError(f'{name} differs from pinned Pack of Pups v2')
    plans = [capacity(False), capacity(True)]
    if tokens is not None:
        replay(tokens, plans)
    cold = TOP_K * LAYERS * SLOT
    return {
        'model': 'LoyalAI/Pack-of-Pups', 'revision': REVISION,
        'metadata_files_verified': metadata_dir is not None,
        'console_qualified': False, 'inference_supported': False,
        'context_cap': CONTEXT,
        'measured_bytes': {'memtotal': MEMTOTAL, 'usable_gtt': GTT, 'usable_vram': VRAM},
        'expert_slot_bytes': SLOT, 'expert_bank_bytes': SLOT * LAYERS * EXPERTS,
        'engram_file_bytes': LOOKUP,
        'assumed_link_bits_per_second': LINK_BPS,
        'cold_expert_bytes_per_token': cold,
        'cold_expert_link_seconds_floor_per_token': cold * 8 / LINK_BPS,
        'reference_q4s_decode_tokens_per_second': REFERENCE_TPS,
        'min_cache_hit_fraction_at_reference_rate': 1 - LINK_BPS / (8 * cold * REFERENCE_TPS),
        'plans': plans,
        'scope': ('Single original PS4, cold serial LRU, packed slots in contiguous arenas. '
                  'Cache slots are optimistic upper bounds using prior workspace reserves. '
                  'Link floors assume one full slot per miss over ideal 1 GbE and exclude '
                  'Engram, input rows, cache demotions, protocol overhead and computation. '
                  'No model execution, GPU allocation or throughput validation.'),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--metadata-dir', type=Path, help='verify pinned pack.json and config.json')
    parser.add_argument('--trace', type=Path, help='JSONL of [40][8] integer expert IDs per token')
    args = parser.parse_args()
    try:
        if args.trace:
            with args.trace.open(encoding='utf-8') as stream:
                result = report(map(json.loads, stream), args.metadata_dir)
        else:
            result = report(metadata_dir=args.metadata_dir)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
