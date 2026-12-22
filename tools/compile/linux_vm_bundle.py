#!/usr/bin/env python3
"""Clear only GFX7 buffer-descriptor ATC for the Linux graphics VM.

Canonical artifacts remain unchanged. Complete byte-checked CLRX disassembly
binds each edited literal to s_mov_b32, rather than a byte-pattern replacement.
Arithmetic, PKRN records, entry addresses and resource metadata are preserved.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct

from audit_bundle import inspect_disassembly
from pkrn import Bundle

SOURCES = {
    '81e821da260d417a7cfde64302f812bbac6323a9f17dd5fe6887ea7d8993d3ca': ('loyal-tentative', 9),
    'd8011a7bd55de8d9336a30af9afa48cb3adae907334d394a4aa8357e5d0c9feb': ('loyal-pair', 6),
    '75dd4fa46d4ad6e85475f3aa0b98a39ef5fe7cbd7192c2d28026a81afcbd3992': ('loyal-graph-index', 11),
    'be4ed494c19ea9d8a97dc08ed7d903baf71bf50cb4664498e068edac23729ccc': ('loyal-graph-state', 55),
    'd584b8b19fb1fc66faaf70ce52091c7a0fddb58d12c603b6db38fc7215d02e3c': ('loyal-graph', 14),
    '207d3e689cb4832dbd911207037edf385b88f205288f616b61f185a8a6e6d2d8': ('loyal-router', 6),
    '1224184df3c61ef22419b5cc720902a6327a2d7616e3e3c8d78bd020b7072db6': ('loyal-head', 6),
    '235396d90004079ed475547a093b40fae3c4688f11f40a711fe63f7ae92a9815': ('loyal-dense', 6),
    '03b9509e218cd873acc6d5971c9928f4d3397dacb54e7b1c6e2ae52456fac0bd': ('loyal-fused', 2),
    '2cf5dba37bb378970ddf2d2eadeada43f9d7c9d83bdebc5cb7464b4cb8969211': ('loyal-activation', 4),
    'ec1b74dc02535fddd1a2b223f4a03d03333ef1a386e13d1b9430dc35e90ae415': ('loyal-v2', 8),
    'fcabd3b377c3dcdda3be23233270d5dc0b63cac4267a0181468c971459c877a5': ('diagnostic', 8),
    '5e06cd28a07f37ed858bf77c9e1feee079a5d5cf8f953f93c053a62cee8e20fa': ('garlic-control', 495),
}


def transform(data, assembly):
    source_sha = hashlib.sha256(data).hexdigest()
    if source_sha not in SOURCES:
        raise ValueError('Linux VM adaptation requires an exact pinned canonical bundle')
    kind, expected = SOURCES[source_sha]
    original = Bundle.parse(data)
    inspect_disassembly(assembly, original.text, [k.entry for k in original.kernels])
    text = bytearray(original.text)
    offsets = []
    for line in assembly.splitlines():
        match = re.fullmatch(
            r'/\*([0-9a-f]{12}): ([0-9a-f]{8}) 0100f000\*/\s+s_mov_b32\s+s[0-9]+, 0x100f000',
            line.strip())
        if not match:
            continue
        instruction = int(match[2], 16)
        if instruction >> 23 != 0x17d or (instruction & 0xffff) != 0x03ff:
            raise ValueError('ATC literal is not a decoded SOP1 s_mov_b32')
        offset = int(match[1], 16) + 4
        before = struct.unpack_from('<I', text, offset)[0]
        if before != 0x0100f000:
            raise ValueError('ATC literal bytes differ from disassembly')
        struct.pack_into('<I', text, offset, before & ~(1 << 24))
        offsets.append(offset)
    if len(offsets) != expected or len(set(offsets)) != expected:
        raise ValueError('ATC descriptor count differs from the pinned audit')
    adapted = Bundle(original.kernels, bytes(text)).encode()
    prefix = len(data) - len(original.text)
    if data[:prefix] != adapted[:prefix]:
        raise ValueError('Linux VM adaptation changed PKRN metadata')
    changed = {i for i, (a, b) in enumerate(zip(data, adapted)) if a != b}
    if changed != {prefix + offset + 3 for offset in offsets}:
        raise ValueError('Linux VM adaptation changed bytes outside the ATC bits')
    return adapted, {
        'schema_version': 1, 'kind': kind,
        'source_bundle_sha256': source_sha,
        'bundle_sha256': hashlib.sha256(adapted).hexdigest(),
        'text_sha256': hashlib.sha256(text).hexdigest(),
        'transformation': 'gfx7-buffer-descriptor-atc-clear-for-linux-vm',
        'changed_bit': 24, 'literal_text_offsets': offsets,
        'arithmetic_instructions_changed': False,
        'kernel_records_changed': False, 'contains_gpu_execution': False,
        'console_qualified': False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=Path, required=True)
    parser.add_argument('--assembly', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    data, receipt = transform(args.bundle.read_bytes(), args.assembly.read_text())
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / 'kernels.bin').write_bytes(data)
    (args.out / 'adaptation.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps({k: v for k, v in receipt.items() if k != 'literal_text_offsets'}))


if __name__ == '__main__':
    main()
