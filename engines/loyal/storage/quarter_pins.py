# SPDX-License-Identifier: GPL-3.0-only
"""Bind four contiguous pieces of each Pups v2 expert to the verified bank."""
import argparse
import hashlib
from pathlib import Path

SLOTS = 40 * 256
SIZE = 850688
ROOT = "6aeee35e3a24b8aace7ca263b78edc44ee3590c4a6daf5b690e261cf65c37540"


def generate(bank):
    slots = (bank / 'slots.sha256').read_bytes()
    if len(slots) != SLOTS * 32 or hashlib.sha256(slots).hexdigest() != ROOT:
        raise ValueError('wrong slot table')
    pins = bytearray()
    with (bank / 'experts.bin').open('rb') as f:
        for i in range(SLOTS):
            data = f.read(SIZE)
            if len(data) != SIZE or hashlib.sha256(data).digest() != slots[i*32:(i+1)*32]:
                raise ValueError(f'wrong expert record {i}')
            for start in range(0, SIZE, SIZE // 4):
                pins.extend(hashlib.sha256(data[start:start+SIZE//4]).digest())
        if f.read(1):
            raise ValueError('unexpected trailing bytes')
    return pins


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bank', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    table = generate(args.bank)
    with args.output.open('xb') as out:
        out.write(table)
    print(hashlib.sha256(table).hexdigest(), len(table))
