"""Header-only 16K feasibility for the separate Qwen3.8-derived Loyal 27B."""
import json

from engines.loyal.plan import GTT, MEMTOTAL, VRAM_PREFIX, MIB, pages
from packages.gguf_inventory import hf_inventory

CHIPS = ('Kujirachan/Loyal-6GB-CHiPS-Abliterated-GGUF', 'e2f80708564863b636f2a32a1fa4366af178db2f')
BASE_HEADER = '80b8f38d0ecda0b0f2c61c8d89c2ead5e20789ed6211e0ee2956c9ebe569a8de'
SOURCES = [
    ('LoyalAI/loyal-6gb', '5a1e0aadca6e25468146e0ef18e1f191102de693', 'loyal-6gb.gguf', BASE_HEADER),
    (*CHIPS, 'loyal-6gb-CHiPS-Abliterated.gguf', BASE_HEADER),
    (*CHIPS, 'loyal-6gb-CHiPS-Abliterated-Q8_0-edits.gguf',
     'dbdc278f5571e097bb07ff0946423f9072eb1ec908e15c26b53accbccf83862f'),
]


def budget(tensors):
    # Whole 256-aligned tensors. File-back the input rows, keep the full
    # classifier resident. Double-buffer the largest remaining projection.
    embed = next(t for t in tensors if t['name'] == 'token_embd.weight')
    head = next(t for t in tensors if t['name'] == 'output.weight')
    blocks = [t for t in tensors if t is not embed and t is not head]
    tile = pages(max(t['bytes'] for t in blocks))
    kv = 16 * 16384 * 4 * 256 * 2 * 2
    state = 48 * (48 * 128 * 128 + 10240 * 3) * 4
    fixed = kv + state + 68*MIB + 2*tile + pages(head['bytes'])
    gpu_free = GTT + VRAM_PREFIX - fixed - 64*MIB  # allow for other GTT users
    if gpu_free < 0:
        raise ValueError('fixed allocations exceed the GPU map')
    host = gpu = transfer = 0
    for t in blocks:
        size = (t['bytes'] + 255) // 256 * 256
        if gpu + size <= gpu_free:
            gpu += size
        else:
            host += size
            transfer += t['bytes']
    gtt = fixed + pages(gpu) - VRAM_PREFIX
    margin = MEMTOTAL - gtt - pages(host) - (432 + 64 + 32) * MIB
    return dict(context=16384, kv_fp16=kv, state_fp32=state, tile_bytes=tile, tiles=2,
                head_bytes=head['bytes'], input_file_bytes=embed['bytes'],
                input_row_bytes=embed['bytes']//embed['dims'][1], gtt_bytes=gtt, gtt_margin_bytes=GTT-gtt,
                host_only_bank_bytes=pages(host), staging_payload_per_decode=transfer,
                physical_margin_bytes=margin, fits_arithmetic_only=margin >= 0 and gtt <= GTT,
                inference_supported=False, console_qualified=False)


def probe(repo, revision, filename, header):
    inv = hf_inventory(repo, revision, filename)
    if inv['header_sha256'] != header or inv['parsed_header_bytes'] > 16 << 20:
        raise ValueError('unexpected dense GGUF header')
    m = inv['metadata']
    if (m['prism.hadamard.sign_mode'] != 'explicit-post' or
            m['qwen35.block_count'] - m['qwen35.nextn_predict_layers'] != 64):
        raise ValueError('unexpected projection or trunk contract')
    return dict(source=inv['source'], header_sha256=header, type_counts=inv['type_counts'],
                sign_mode=m['prism.hadamard.sign_mode'], trunk_layers=64,
                transformed_projections=len(m['prism.hadamard.weight_names']),
                capacity=budget(inv['tensors']))


if __name__ == '__main__':
    print(json.dumps([probe(*row) for row in SOURCES], indent=2))
