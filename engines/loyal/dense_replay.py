"""One-PS4 memory replay of the exact LoyalAI/loyal-6gb GGUF on a lab host.

One simulated GPU address range includes the existing 896 MiB VRAM prefix.
The host bank is exclusive except for disposable copies in still-unused KV.
All writes and readers are synchronous. No device access or inference.
"""
import argparse
import hashlib
import json
import mmap
import os
from pathlib import Path

from engines.loyal.dense import BASE_HEADER, SOURCES
from engines.loyal.plan import CONTEXT, GTT, MEMTOTAL, MIB, VRAM_PREFIX, pages
from packages.gguf_inventory import Header

SOURCE_SHA = 'fd6c4ab8bad7bd626b70c14fe139818b2501c54ced96130672afc01aed8ec079'
CHIPS_SHA = '29d7703ed9cdf4e2a8bafc42e838972a6fe6179dbdcacd0dfdad39c1af8092cf'
SOURCE_SIZE = 6163839520
ROW = 4 * 256 * 2  # one position in one layer of K or V
PLANE = CONTEXT * ROW
PLANES = 16 * 2
STATE = 48 * (48 * 128 * 128 + 10240 * 3) * 4
RUNTIME = STATE + 68 * MIB
HOST_RESERVE = (432 + 64 + 32) * MIB
GPU_LIMIT = VRAM_PREFIX + GTT - 64 * MIB
EMBED = 'token_embd.weight'


def groups():
    """Only share a rotation between projections consuming the same vector."""
    for layer in range(64):
        if layer % 4 == 3:
            front, out = ('attn_q', 'attn_k', 'attn_v'), 'attn_output'
        else:
            front, out = ('attn_qkv', 'attn_gate'), 'ssm_out'
        for group in (front, (out,), ('ffn_gate', 'ffn_up'), ('ffn_down',)):
            yield tuple(f'blk.{layer}.{key}.weight' for key in group)


def layout(tensors):
    table = {t['name']: t for t in tensors}
    projected = [name for group in groups() for name in group]
    if len(table) != len(tensors) or set(projected) != {
            name for name, t in table.items() if t['codec'] == 'TQ1_0'}:
        raise ValueError('unexpected projection set')
    tile = pages(max(table[name]['bytes'] for name in projected))
    limit = GPU_LIMIT - PLANES * PLANE - RUNTIME - 2 * tile
    resident, bank, tails = {}, {}, {}
    hot = cold = 0

    # At 1K, 4K, 8K and 12K positions each 32 MiB plane can still
    # accommodate 4, 3, 2 and 1 complete projections, respectively.
    qkv = [n for n in projected if n.endswith('.attn_qkv.weight')]
    side = [n for n in projected if n.endswith(('.attn_gate.weight',
                                               '.ssm_out.weight', '.attn_output.weight'))]
    packs = [(side[i], side[i+PLANES], qkv[i], side[i+2*PLANES]) for i in range(PLANES)]
    preferred = {name for pack in packs for name in pack}
    # Keep all other weights except the required spill. Interleave
    # the equal-size FFN candidates so staging spans the whole trunk.
    base = [n for n in table if n != EMBED and n not in projected]
    candidates = [n for n in projected if n not in preferred]
    candidates.sort(key=lambda n: (-table[n]['bytes'], n.split('.')[2]))
    for name in base + candidates + sorted(preferred):
        size = (table[name]['bytes'] + 255) // 256 * 256
        if name not in preferred and hot + size <= limit:
            resident[name] = hot
            hot += size
        else:
            if name not in projected:
                raise ValueError('fixed weights do not fit')
            bank[name] = cold
            cold += size
    kv = pages(hot)
    for i, pack in enumerate(packs):
        end = kv + (i + 1) * PLANE
        for name in pack:
            end -= table[name]['bytes']
            floor = kv + i * PLANE
            if end < floor or end % 256 or name not in bank:
                raise ValueError('invalid KV tail placement')
            tails[name] = (end, (end - floor) // ROW)
    slots = kv + PLANES * PLANE
    gpu = slots + 2 * tile + RUNTIME
    margin = MEMTOTAL - HOST_RESERVE - pages(cold) - (gpu - VRAM_PREFIX)
    if gpu > GPU_LIMIT or margin < 0:
        raise ValueError('placement exceeds console budget')
    full = pages(hot + cold) + RUNTIME + PLANES * PLANE - VRAM_PREFIX
    capacity = dict(vram_bytes=VRAM_PREFIX, gtt_bytes=gpu - VRAM_PREFIX,
                    host_bank_bytes=pages(cold), physical_margin_bytes=margin,
                    tile_bytes=tile, kv_bytes=PLANES * PLANE, fp32_state_bytes=STATE,
                    staged_projections=len(bank), resident_weights=len(resident),
                    minimum_usable_gtt_for_no_staging_including_reserve=full + 64*MIB,
                    physical_margin_if_no_staging=MEMTOTAL - HOST_RESERVE - full)
    return capacity, resident, bank, tails, kv, slots


def replay(f, native=None):
    if os.fstat(f.fileno()).st_size != SOURCE_SIZE:
        raise ValueError('wrong file size')
    inv = Header(f.read(16 * MIB)).inventory(SOURCE_SIZE)
    if inv['header_sha256'] != BASE_HEADER:
        raise ValueError('wrong GGUF header')
    meta = inv['metadata']
    if (meta['prism.hadamard.sign_mode'] != 'explicit-post' or
            set(meta['prism.hadamard.weight_names']) != {n for g in groups() for n in g}):
        raise ValueError('wrong transform')
    cap, hot, bank, tails, kv, slots = layout(inv['tensors'])
    table = {t['name']: t for t in inv['tensors']}
    with mmap.mmap(-1, slots + 2 * cap['tile_bytes']) as gpu, mmap.mmap(-1, cap['host_bank_bytes']) as host:
        # Hash the very bytes being placed. Stream the input table through
        # the same bounded read buffer, retaining no duplicate weight file.
        f.seek(0)
        sha = hashlib.sha256()
        check = {}
        def load_until(end, dst=None, offset=0):
            digest = hashlib.sha256()
            while f.tell() < end:
                data = f.read(min(4*MIB, end - f.tell()))
                if not data:
                    raise ValueError('short GGUF read')
                sha.update(data)
                digest.update(data)
                if dst is not None:
                    dst[offset:offset+len(data)] = data
                    offset += len(data)
            return digest.digest()
        for t in sorted(table.values(), key=lambda t: t['absolute_offset']):
            name = t['name']
            load_until(t['absolute_offset'])
            start = hot.get(name, bank.get(name, 0))
            dst = None if name == EMBED else (gpu if name in hot else host)
            check[name] = load_until(t['absolute_offset'] + t['bytes'], dst, start)
        load_until(SOURCE_SIZE)
        source = {SOURCE_SHA: SOURCES[0], CHIPS_SHA: SOURCES[1]}.get(sha.hexdigest())
        if not source:
            raise ValueError('wrong GGUF payload')
        for name, (at, _) in tails.items():
            n = table[name]['bytes']
            gpu[at:at+n] = memoryview(host)[bank[name]:bank[name]+n]
        projected = [n for g in groups() for n in g]
        schedule = projected + [n for n in hot if table[n]['codec'] != 'TQ1_0']
        if native:
            from engines.loyal.native_stage import Native
            stage = Native(native, projected, table, cap, hot, bank, tails, kv)
        results = []
        previous = 0
        for positions in (1024, 4096, 8192, 12288, CONTEXT):
            # Poison every newly occupied K and V row before looking up
            # any weight. Reading an evicted alias must fail its digest.
            for plane in range(PLANES):
                start = kv + plane * PLANE
                gpu[start+previous*ROW:start+positions*ROW] = b'\xa5' * ((positions-previous)*ROW)
            previous = positions
            copied = count = hits = 0
            if native:
                stage.begin(positions, 32 if positions < CONTEXT else 1)
            for index, name in enumerate(schedule):
                n = table[name]['bytes']
                if name in hot:
                    at, kind = hot[name], 0
                elif name in tails and positions <= tails[name][1]:
                    at, kind = tails[name][0], 1
                    hits += 1
                else:
                    kind = 2
                    at = slots + (count % 2)*cap['tile_bytes']
                    gpu[at:at+n] = memoryview(host)[bank[name]:bank[name]+n]
                    count += 1
                    copied += n
                if hashlib.sha256(memoryview(gpu)[at:at+n]).digest() != check[name]:
                    raise ValueError(f'weight mismatch at {positions} positions in {name}')
                if native and index < len(projected):
                    stage.check(index, at, n, kind, bank.get(name))
            results.append(dict(live_positions=positions, tail_hits=hits, copies=count,
                                staged_bytes_per_sweep=copied, verified_weights=len(check)-1))
        if native:
            stage.close()
    return dict(model=source[0], revision=source[1], sha256=sha.hexdigest(),
                verified_bytes=SOURCE_SIZE, capacity=cap, sweeps=results,
                transform_groups=len(list(groups())), projections=400,
                tail_last_safe_positions=sorted({last for _, last in tails.values()}),
                extra_bytes_copied_at_load=sum(table[n]['bytes'] for n in tails),
                input_embedding_file_backed=True, console_qualified=False,
                inference_supported=False, execution='host byte replay only')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model', type=Path)
    parser.add_argument('--native', type=Path)
    args = parser.parse_args()
    with args.model.open('rb') as model:
        result = replay(model, args.native)
    if args.native:
        result['native_checked_ops'] = 400 * len(result['sweeps'])
        result['microbatch_rows'] = [32, 32, 32, 32, 1]
    print(json.dumps(result, indent=2))
