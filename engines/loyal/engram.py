"""Lossless 4 KiB lookup pages for Pack of Pups v2. Offline experiment only."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import random

from engines.loyal.plan import LOOKUP, REVISION
from engines.loyal.prepare import SUMS

SHARDS, ROWS, WIDTH = 128, 1_250_028, 128
PAGE, GROUP, HEADS = 4096, 148, 16
PAGES = (ROWS + GROUP - 1) // GROUP
TRITS = (ROWS * WIDTH + 4) // 5
SCALES = PAGE - 2 * GROUP  # Last 296 bytes. Keep original little-endian FP16 bits.


def pack_shard(source, rows=ROWS):
    """Keep trit streams intact. Adjacent pages can share one boundary byte."""
    end = (rows * WIDTH + 4) // 5
    if len(source) != end + 2 * rows:
        raise ValueError('wrong source shard size')
    pages = bytearray(((rows + GROUP - 1) // GROUP) * PAGE)
    for first in range(0, rows, GROUP):
        last = min(first + GROUP, rows)
        start = first // GROUP * PAGE
        a, b = first * WIDTH // 5, (last * WIDTH + 4) // 5
        pages[start:start+b-a] = source[a:b]
        dst = start + SCALES
        pages[dst:dst+2*(last-first)] = source[end+2*first:end+2*last]
    return pages


def verify_shard(pages, source, rows=ROWS):
    """Check all trits, both copies of boundary bytes, scales and padding."""
    end = (rows * WIDTH + 4) // 5
    if len(pages) != ((rows + GROUP - 1) // GROUP) * PAGE or len(source) != end + 2 * rows:
        raise ValueError('wrong shard length')
    cursor = 0
    for i, first in enumerate(range(0, rows, GROUP)):
        count = min(GROUP, rows - first)
        phase = first * WIDTH % 5
        size = (phase + count * WIDTH + 4) // 5
        page = pages[i*PAGE:(i+1)*PAGE]
        scale = end + 2 * first
        if (page[:size] != source[cursor:cursor+size]
                or page[SCALES:SCALES+2*count] != source[scale:scale+2*count]
                or any(page[size:SCALES]) or any(page[SCALES+2*count:])):
            raise ValueError(f'wrong bytes on page {i}')
        cursor += (phase + count * WIDTH) // 5


def read_row(fd, row_id):
    """Return original trit bytes, starting digit and scale bytes in one pread."""
    return read_rows(fd, [row_id])[0]


def read_rows(fd, ids):
    """One exact page read per unique page, in file order. Restore request order."""
    keys = list(ids)
    if any(type(k) is not int or not 0 <= k < ROWS * SHARDS for k in keys):
        raise ValueError('invalid Engram row')
    result = {}
    previous = None
    for key in sorted(set(keys)):
        shard, row = divmod(key, ROWS)
        group, local = divmod(row, GROUP)
        index = shard * PAGES + group
        if index != previous:
            page = os.pread(fd, PAGE, index * PAGE)
            if len(page) != PAGE:
                raise ValueError('short Engram page')
            previous = index
        phase = row * WIDTH % 5
        start = (local * WIDTH + group * GROUP * WIDTH % 5) // 5
        scale = SCALES + 2 * local
        result[key] = page[start:start+(phase+WIDTH+4)//5], phase, page[scale:scale+2]
    return [result[k] for k in keys]


def prepare(folder, out):
    manifest = (folder / 'SHA256SUMS').read_bytes()
    if hashlib.sha256(manifest).hexdigest() != SUMS:
        raise ValueError('wrong Pack of Pups v2 checksum manifest')
    checks = {name: h for h, name in (line.split('  ', 1) for line in manifest.decode().splitlines())}
    out.mkdir(exist_ok=False)
    tmp = out / 'engram.partial'
    digest = hashlib.sha256()
    rng = random.Random(42)
    probes = 0
    with tmp.open('x+b') as f:
        for i in range(SHARDS):
            name = f'lookup/{i:03}.tern'
            src = (folder / name).read_bytes()
            if hashlib.sha256(src).hexdigest() != checks[name]:
                raise ValueError(f'wrong source bytes in {name}')
            f.write(pack_shard(src))
            f.seek(i * PAGE * PAGES)
            stored = f.read(PAGE * PAGES)
            verify_shard(stored, src)
            digest.update(stored)
            for row in [0, GROUP - 1, GROUP, ROWS - 1, *rng.sample(range(ROWS), 64)]:
                raw, phase, scale = read_row(f.fileno(), i * ROWS + row)
                a, b = row * WIDTH // 5, ((row + 1) * WIDTH + 4) // 5
                if (raw != src[a:b] or phase != row * WIDTH % 5
                        or scale != src[TRITS+2*row:TRITS+2*row+2]):
                    raise ValueError(f'row mismatch in {name} row {row}')
                probes += 1
    total = tmp.stat().st_size
    if total != PAGE * PAGES * SHARDS or LOOKUP != SHARDS * (TRITS + 2 * ROWS):
        raise ValueError('unexpected Engram size')
    tmp.rename(out / 'engram.bin')
    report = dict(revision=REVISION, verified_shards=SHARDS, verified_rows=SHARDS * ROWS,
                  random_access_checks=probes, source_bytes=LOOKUP, cache_bytes=total,
                  extra_bytes=total - LOOKUP, sha256=digest.hexdigest(), source_roundtrip=True,
                  rows_per_page=GROUP, pages_per_shard=PAGES, page_bytes=PAGE,
                  rows_per_token=HEADS, max_logical_read_bytes_per_token=HEADS * PAGE,
                  scope='Lookup only. Logical reads exclude filesystem and network amplification.',
                  console_qualified=False, inference_supported=False)
    (out / 'receipt.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    print(json.dumps(prepare(args.source, args.output), indent=2))
