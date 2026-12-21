"""Prepare a discardable, byte-preserving expert read cache for Pack of Pups."""
import argparse
from contextlib import ExitStack
import hashlib
import json
import mmap
from pathlib import Path
import struct

import numpy as np

from engines.loyal.plan import EXPERTS, LAYERS, REVISION, SLOT

SUMS = 'ba793eeceadd148d380ef3508f729cffa56b3bbf9aac36b3d57ad579f739123e'
ASSETS = {
    "slots.sha256": "6aeee35e3a24b8aace7ca263b78edc44ee3590c4a6daf5b690e261cf65c37540",
    "steps.f32": "1d72f89d78fc7a0899c9bc90fbc276cd28bb0478f761641f866eea76db6e25a2",
    "signs-512.f32": "da1e1126b36ce3d9b5cace27bf0e2e229cc2b2636020d848fb7176f75988a0ca",
    "signs-2048.f32": "654accd4e5a95f8fedbf82e1acad39645d867e2ffdbbeb492ad79bd12d4ebc0d"
}
# Rows, columns, byte offsets of trits, scales, ratios. Each plane is
# 256-byte aligned. A slot never needs a read from its neighbor.
PLANES = {
    'gate_up_proj': (1024, 2048, 0, 419584, 435968),
    'down_proj': (2048, 512, 567040, 776960, 785152),
}


def verify(folder):
    sums = (folder / 'SHA256SUMS').read_bytes()
    if hashlib.sha256(sums).hexdigest() != SUMS:
        raise ValueError('wrong LoyalAI/Pack-of-Pups checksum manifest')
    files = sums.decode().splitlines()
    for line in files:
        want, name = line.split('  ', 1)
        with (folder / name).open('rb') as f:
            if hashlib.file_digest(f, 'sha256').hexdigest() != want:
                raise ValueError(f'wrong source bytes in {name}')
    return len(files)


def shard(stack, path):
    f = stack.enter_context(path.open('rb'))
    buf = stack.enter_context(mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ))
    start = 8 + struct.unpack_from('<Q', buf)[0]
    table = json.loads(buf[8:start])

    def plane(key, dtype, shape):
        entry = table[key]
        a, b = entry['data_offsets']
        size = int(np.prod(shape)) * {'I64': 8, 'F16': 2, 'U8': 1}[dtype]
        if (entry['dtype'] != dtype or entry['shape'] != shape
                or b - a != size or a < 0 or start + b > len(buf)):
            raise ValueError(f'invalid {key}')
        return buf, start + a, size

    return plane


def streams(pair, layer, proj):
    main, steps = pair
    key = f'model.language_model.layers.{layer}.mlp.experts.{proj}'
    rows, cols, *_ = PLANES[proj]
    rows *= 64
    buf, off, _ = main(key + '.shape', 'I64', [2])
    if struct.unpack_from('<qq', buf, off) != (rows, cols):
        raise ValueError(f'wrong shard shape for {key}')
    return (main(key + '.trits', 'U8', [(rows * cols + 4) // 5]),
            main(key + '.scale', 'F16', [rows, cols // 256]),
            steps(key + '.ratio', 'U8', [rows * cols // 16]))


def slices(proj, expert):
    rows, cols, trit, scale, ratio = PLANES[proj]
    n = rows * cols
    first = (expert % 64) * n
    return ((trit, first // 5, (first + n + 4) // 5 - first // 5),
            (scale, first // 128, n // 128), (ratio, first // 16, n // 16))


def write_bank(out, pairs):
    hashes = bytearray()
    with out.open('xb') as f:
        for layer in range(LAYERS):
            for pair in pairs:
                data = {p: streams(pair, layer, p) for p in PLANES}
                for expert in range(64):
                    slot = bytearray(SLOT)
                    for p, planes in data.items():
                        for (buf, off, size), (dst, src, count) in zip(planes, slices(p, expert), strict=True):
                            if src + count > size:
                                raise ValueError('plane overrun')
                            slot[dst:dst+count] = buf[off+src:off+src+count]
                    hashes.extend(hashlib.sha256(slot).digest())
                    f.write(slot)
    return hashes


def check_bank(path, pairs, hashes):
    """Reconstruct each complete donor stream, checking duplicated boundary bytes."""
    with path.open('rb') as f:
        i = 0
        for layer in range(LAYERS):
            for pair in pairs:
                planes = {p: [bytearray(), bytearray(), bytearray()] for p in PLANES}
                for expert in range(64):
                    slot = f.read(SLOT)
                    if len(slot) != SLOT or hashlib.sha256(slot).digest() != hashes[32*i:32*i+32]:
                        raise ValueError(f'corrupt slot {i}')
                    i += 1
                    for p, (rows, cols, *starts) in PLANES.items():
                        n = rows * cols
                        phase = expert * n % 5
                        sizes = [(phase + n + 4) // 5, n // 128, n // 16]
                        for j, (start, size) in enumerate(zip(starts, sizes, strict=True)):
                            block = slot[start:start+size]
                            if j == 0 and phase:
                                if planes[p][0][-1] != block[0]:
                                    raise ValueError('broken trit boundary')
                                block = block[1:]
                            planes[p][j].extend(block)
                for p, restored in planes.items():
                    for data, (buf, off, size) in zip(restored, streams(pair, layer, p), strict=True):
                        if data != buf[off:off+size]:
                            raise ValueError(f'failed source round trip for layer {layer} {p}')
        if f.read(1) or i != EXPERTS * LAYERS:
            raise ValueError('unexpected bank length')


def step_lut(levels):
    digits = (np.arange(81)[:, None] // (1, 3, 9, 27) % 3 - 1).astype('<f4')
    used = np.maximum(1, np.count_nonzero(digits, axis=1)).astype('<f4')
    steps = np.clip(1 + np.asarray(levels, dtype='<f4')[:, None] / np.sqrt(used), 0.125, 2)
    return (steps[:, :, None] * digits).astype('<f4')


def prepare(folder, out):
    checked = verify(folder)
    meta = json.loads((folder / 'pack.json').read_bytes())
    out.mkdir(exist_ok=False)
    bank = out / 'experts.bin'
    with ExitStack() as stack:
        pairs = [(shard(stack, folder / f'experts-{i:05}-of-00004.safetensors'),
                  shard(stack, folder / f'expert-steps-{i:05}-of-00004.safetensors'))
                 for i in range(1, 5)]
        hashes = write_bank(bank, pairs)
        check_bank(bank, pairs, hashes)
    assets = {'slots.sha256': hashes, 'steps.f32': step_lut(meta['levels']).tobytes()}
    for n in (512, 2048):
        assets[f'signs-{n}.f32'] = np.asarray(meta['signs'][str(n)], dtype='<f4').tobytes()
    for name, data in assets.items():
        (out / name).write_bytes(data)
    report = dict(revision=REVISION, verified_files=checked, slots=LAYERS * EXPERTS,
                  slot_bytes=SLOT, bank_bytes=bank.stat().st_size, source_roundtrip=True,
                  sha256={k: hashlib.sha256(v).hexdigest() for k, v in assets.items()},
                  console_qualified=False, inference_supported=False)
    if report['sha256'] != ASSETS:
        raise ValueError('cache assets differ from verified v2 layout')
    (out / 'receipt.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    print(json.dumps(prepare(args.source, args.output), indent=2))
