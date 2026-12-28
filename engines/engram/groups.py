# SPDX-License-Identifier: GPL-3.0-only
"""Offline packed Engram groups. The only job here is to preserve pinned model bytes."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import json
import os
import socket
import struct
from engines.engram import bench
from engines.common.local_files import check_directory, require_regular_local

RESET = bench.RESET
MASK = (1 << 18) - 1
PAGE = 4096
MAX_KEYS = 16384
SIZES = [
    10000019,
    10000079,
    10000103,
    10000121,
    10000139,
    10000141,
    10000169,
    10000189,
    10000223,
    10000229,
    10000247,
    10000253,
    10000261,
    10000271,
    10000303,
    10000339,
]
BASES = [sum(SIZES[:i]) for i in range(16)]


def encode(ids):
    y = z = RESET
    for x in ids:
        if type(x) is not int or not 0 <= x < 248320:
            raise ValueError("invalid id")
        pair = (x << 36) | (y << 18)
        yield pair, pair + z + 1
        z, y = (RESET if x == RESET else y), x


def records(key):
    x = key >> 36
    y = (key >> 18) & MASK
    z = (key & MASK) - 1
    v = (x * 23703573157769) ^ (y * 20109073645365)
    a = 0
    if z >= 0:
        v ^= z * 8052911324071
        a = 8
    for i in range(a, a + 8):
        yield BASES[i] + v % SIZES[i]


def pieces(model, key):
    # Yield file page, byte offset, length, destination. The initial template
    # stores trit phases exactly as engines/engram/lookup.c.
    t = bytearray(704 if model == "qwen" else 256)
    parts = []
    for j, row in enumerate(records(key)):
        if model == "qwen":
            page, start = divmod(436604208 + row * 88, PAGE)
            n = min(PAGE - start, 88)
            parts.append((page, start, n, j * 88))
            if n < 88:
                parts.append((page + 1, 0, 88 - n, j * 88 + n))
        else:
            shard, r = divmod(row, 1250028)
            block, at = divmod(r, 148)
            page = 8447 * shard + block
            phase = (128 * r) % 5
            start = (128 * r) // 5 - (128 * block * 148) // 5
            parts.extend(
                [
                    (page, start, (phase + 132) // 5, 32 * j),
                    (page, PAGE - 296 + at * 2, 2, 32 * j + 28),
                ]
            )
            t[32 * j + 27] = phase
    return t, parts


def unchanged(f, stat):
    s = os.fstat(f.fileno())
    if (s.st_dev, s.st_ino, s.st_size, s.st_ctime_ns) != stat:
        raise ValueError("input changed")


def stamp(f):
    require_regular_local(f.fileno())
    s = os.fstat(f.fileno())
    return s.st_dev, s.st_ino, s.st_size, s.st_ctime_ns


def make(dest, model, src, pin, keys, block):
    # One sequential pass, independent of the number of hash buckets requested.
    chunks = defaultdict(list)
    size = 8 << 20
    tags = struct.pack("<%dQ" % len(keys), *keys)
    per = PAGE // block
    packed = bytearray(PAGE * ((len(keys) + per - 1) // per))
    for i, key in enumerate(keys):
        offset = (i // per) * PAGE + (i % per) * block
        template, parts = pieces(model, key)
        packed[offset : offset + block] = template
        for page, pos, n, dst in parts:
            step, index = divmod(page * PAGE + pos, size)
            chunks[step].append((index, n, offset + dst))
    h = sha256()
    with src.open("rb") as f:
        mark = stamp(f)
        step = 0
        while buf := f.read(size):
            h.update(buf)
            for start, n, dst in chunks.pop(step, []):
                if start + n > len(buf):
                    raise ValueError("short source")
                packed[dst : dst + n] = buf[start : start + n]
            step += 1
        unchanged(f, mark)
    if h.hexdigest() != pin or chunks:
        raise ValueError("model digest")
    checksum = b"".join(sha256(packed[i : i + PAGE]).digest() for i in range(0, len(packed), PAGE))
    index = tags + checksum
    digest = sha256(bytes.fromhex(pin) + index).hexdigest()
    for suffix, data in (("idx", index), ("bank", packed)):
        with open(dest / (model + "." + suffix), "xb") as f:
            stamp(f)
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
    return dict(
        model_sha256=pin,
        index_root=digest,
        keys=len(keys),
        index_bytes=len(index),
        bank_bytes=len(packed),
        bank_sha256=sha256(packed).hexdigest(),
    )


def ids(path):
    with path.open("rb") as f:
        stamp(f)
        data = f.read(4 * (1 << 20) + 1)
    if not data or len(data) % 4 or len(data) > 4 * (1 << 20):
        raise ValueError("expected 1 to 1048576 little endian u32 token IDs per file")
    return [x for (x,) in struct.iter_unpack("<I", data)]


def select(prior, corpus, limit):
    if not 1 <= limit <= 1 << 20:
        raise ValueError("invalid key limit")
    reserved = {}
    counts = Counter()
    for path in prior:
        for keys in encode(ids(path)):
            reserved.update(dict.fromkeys(keys))
    for path in corpus:
        for keys in encode(ids(path)):
            counts.update(keys)
    for k, _ in counts.most_common(limit):
        reserved[k] = None
    keys = sorted(list(reserved)[:limit])
    if not keys:
        raise ValueError("no training IDs")
    return keys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=["pups", "qwen"])
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--prior", type=Path, action="append", default=[])
    parser.add_argument("--corpus", type=Path, action="append", default=[])
    parser.add_argument("--keys", type=int, default=MAX_KEYS)
    args = parser.parse_args()
    if [n for _, n in socket.if_nameindex()] != ["lo"]:
        raise ValueError("requires an offline network namespace")
    os.umask(0o077)
    keys = select(args.prior, args.corpus, args.keys)
    pin, block = (bench.MAIN, 704) if args.model == "qwen" else (bench.PUPS, 256)
    check_directory(args.out.parent)
    args.out.mkdir(mode=0o700)
    receipt = make(args.out, args.model, args.source, pin, keys, block)
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
