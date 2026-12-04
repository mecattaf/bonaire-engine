#!/usr/bin/env python3
"""Strict PKRN interchange and ELF64 extractor. GPL-3.0-or-later.

Format/descriptor donor: Garlic e8263d9, pc/gpu.py and pc/export_chat.py.
No ELF relocation is silently applied. Only descriptor-entry relocations are
allowed: entries are resolved from .text symbols instead of relocated .kd data.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import struct

HEADER = struct.Struct('<4sII')
RECORD = struct.Struct('<32sIIIII')
CONTROL_SHA256 = '5e06cd28a07f37ed858bf77c9e1feee079a5d5cf8f953f93c053a62cee8e20fa'
CONTROL_TEXT_SHA256 = '1bfafc89262aecd93ea02e2465ba562cf4c650c12f59c604e36abb28bd10873d'


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class Kernel:
    name: str
    entry: int
    rsrc1: int
    rsrc2: int
    user_sgprs: int
    kernarg_sgpr: int

    def validate(self, text_size: int) -> None:
        if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,30}', self.name):
            raise ValueError(f'invalid or truncated kernel name: {self.name!r}')
        if self.entry % 256 or not 0 <= self.entry < text_size:
            raise ValueError(f'{self.name}: invalid 256-byte-aligned entry')
        if self.user_sgprs != 6 or self.kernarg_sgpr != 4:
            raise ValueError(f'{self.name}: six-SGPR/kernarg-at-4 ABI required')
        if ((self.rsrc2 >> 1) & 31) != self.user_sgprs:
            raise ValueError(f'{self.name}: RSRC2 user-SGPR count disagrees')
        if self.rsrc2 & 1:
            raise ValueError(f'{self.name}: scratch is unsupported')
        if self.lds_bytes > 65536:
            raise ValueError(f'{self.name}: LDS exceeds Bonaire addressable limit')

    @property
    def lds_bytes(self) -> int:
        return ((self.rsrc2 >> 15) & 0x1ff) * 512

    def record(self) -> dict:
        return dict(name=self.name, entry_offset=self.entry, rsrc1=self.rsrc1,
                    rsrc2=self.rsrc2, user_sgprs=self.user_sgprs,
                    kernarg_sgpr=self.kernarg_sgpr,
                    lds_allocation_bytes=self.lds_bytes, scratch_bytes=0)


@dataclass(frozen=True)
class Bundle:
    kernels: tuple[Kernel, ...]
    text: bytes

    @classmethod
    def parse(cls, data: bytes) -> 'Bundle':
        if len(data) < HEADER.size:
            raise ValueError('truncated PKRN header')
        magic, n, text_size = HEADER.unpack_from(data)
        if magic != b'PKRN' or not 0 < n <= 65536 or not text_size:
            raise ValueError('invalid PKRN header')
        text_offset = HEADER.size + n * RECORD.size
        if len(data) != text_offset + text_size:
            raise ValueError('PKRN size mismatch, truncation or trailing data')
        kernels = []
        names = set()
        entries = set()
        for i in range(n):
            raw, *values = RECORD.unpack_from(data, HEADER.size + i * RECORD.size)
            head, zero, tail = raw.partition(b'\0')
            if not zero or any(tail):
                raise ValueError('noncanonical PKRN name padding')
            try:
                name = head.decode('ascii')
            except UnicodeDecodeError as exc:
                raise ValueError('non-ASCII PKRN symbol') from exc
            k = Kernel(name, *values)
            k.validate(text_size)
            if name in names or k.entry in entries:
                raise ValueError('duplicate PKRN kernel or entry')
            names.add(name)
            entries.add(k.entry)
            kernels.append(k)
        return cls(tuple(kernels), data[text_offset:])

    def encode(self) -> bytes:
        out = HEADER.pack(b'PKRN', len(self.kernels), len(self.text))
        out += b''.join(RECORD.pack(k.name.encode(), k.entry, k.rsrc1, k.rsrc2,
                                    k.user_sgprs, k.kernarg_sgpr) for k in self.kernels)
        out += self.text
        self.parse(out)
        return out

    def manifest(self, *, compiler: dict, status: str = 'harvested',
                 descriptors: dict | None = None) -> dict:
        if status not in ('harvested', 'builds', 'parity', 'benched', 'verified'):
            raise ValueError('invalid provenance ladder rung')
        descriptors = descriptors or {}
        return dict(schema_version=1, format='PKRN', target='gfx704',
                    bundle_sha256=sha256(self.encode()), text_sha256=sha256(self.text),
                    text_bytes=len(self.text), kernel_count=len(self.kernels),
                    compiler=compiler, status=status, evidence_location='lab',
                    kernels=[dict(**k.record(), **descriptors.get(k.name, {}))
                             for k in self.kernels])


class Elf:
    """Bounded little-endian ELF64 parser for AMDGPU relocatable objects."""
    def __init__(self, data: bytes):
        self.data = data
        if len(data) < 64 or data[:6] != b'\x7fELF\x02\x01':
            raise ValueError('expected little-endian ELF64')
        typ, machine = struct.unpack_from('<HH', data, 16)
        if typ != 1 or machine != 224:
            raise ValueError('expected AMDGPU ET_REL')
        self.flags = struct.unpack_from('<I', data, 48)[0]
        shoff = struct.unpack_from('<Q', data, 40)[0]
        entsize, n, names_index = struct.unpack_from('<HHH', data, 58)
        if entsize != 64 or not n or names_index >= n:
            raise ValueError('invalid ELF section table')
        self.slice(shoff, n * entsize)
        self.sections = [struct.unpack_from('<IIQQQQIIQQ', data, shoff + i * 64)
                         for i in range(n)]
        names = self.section_data(names_index)
        self.section_names = [self.cstring(names, s[0]) for s in self.sections]
        self.symbols = {}
        for i, s in enumerate(self.sections):
            if s[1] != 2:
                continue
            if s[9] != 24 or s[5] % 24:
                raise ValueError('invalid ELF symbol table')
            strings = self.section_data(s[6])
            syms = self.section_data(i)
            for off in range(0, len(syms), 24):
                name, info, other, sec, value, size = struct.unpack_from('<IBBHQQ', syms, off)
                if name:
                    name = self.cstring(strings, name)
                    # LLVM emits absolute *.private_seg_size resource symbols.
                    # They are constants, not unresolved external references.
                    if sec == 0 or (sec >= n and sec != 0xfff1):
                        raise ValueError(f'undefined/external ELF symbol: {name}')
                    if name in self.symbols:
                        raise ValueError(f'duplicate ELF symbol: {name}')
                    self.symbols[name] = (sec, value, size, info)
        # Descriptor entry offsets are resolved by .text symbols; any other
        # relocation would require a linker and is deliberately rejected.
        for i, s in enumerate(self.sections):
            if s[1] not in (4, 9) or not s[5]:
                continue
            if s[1] != 4 or s[9] != 24 or s[5] % 24 or s[7] >= n:
                raise ValueError('unsupported ELF relocation section')
            target = s[7]
            desc_entries = {v + 16 for name, (sec, v, _, _) in self.symbols.items()
                            if name.endswith('.kd') and sec == target}
            for off in range(0, s[5], 24):
                where, info, addend = struct.unpack_from('<QQq', self.section_data(i), off)
                if self.section_names[target] != '.rodata' or where not in desc_entries:
                    raise ValueError('unsupported text/data relocation')

    def slice(self, off: int, size: int) -> bytes:
        if off < 0 or size < 0 or off > len(self.data) - size:
            raise ValueError('ELF range outside file')
        return self.data[off:off + size]

    def section_data(self, i: int) -> bytes:
        if not 0 <= i < len(self.sections):
            raise ValueError('ELF section index out of bounds')
        s = self.sections[i]
        return self.slice(s[4], s[5])

    @staticmethod
    def cstring(strings: bytes, off: int) -> str:
        if off >= len(strings):
            raise ValueError('ELF string offset out of bounds')
        end = strings.find(b'\0', off)
        if end < 0:
            raise ValueError('unterminated ELF string')
        return strings[off:end].decode('ascii')

    def export(self) -> tuple[Bundle, dict]:
        # LLVM 21.1.8 llvm/BinaryFormat/ELF.h: EF_AMDGPU_MACH mask=0xff,
        # EF_AMDGPU_MACH_AMDGCN_GFX704=0x26. Never label retargeted RDNA
        # resources/instructions as a Bonaire PKRN bundle.
        if self.flags & 0xff != 0x26:
            raise ValueError('Bonaire PKRN export requires ELF gfx704 (0x26)')
        if '.text' not in self.section_names:
            raise ValueError('ELF missing .text')
        text_index = self.section_names.index('.text')
        text = self.section_data(text_index)
        kernels, desc = [], {}
        for symbol, (sec, offset, size, _) in sorted(self.symbols.items()):
            if not symbol.endswith('.kd'):
                continue
            name = symbol[:-3]
            if name not in self.symbols or self.symbols[name][0] != text_index:
                raise ValueError(f'{name}: missing .text entry symbol')
            entry, entry_size = self.symbols[name][1:3]
            if not entry_size or entry > len(text) - entry_size:
                raise ValueError(f'{name}: kernel symbol range outside .text')
            if size != 64:
                raise ValueError(f'{name}: AMDHSA descriptor symbol must cover 64 bytes')
            section = self.section_data(sec)
            kd = section[offset:offset + 64]
            if len(kd) != 64:
                raise ValueError('truncated AMDHSA descriptor')
            lds, scratch, kernarg_size = struct.unpack_from('<III', kd)
            rsrc1, rsrc2, props = struct.unpack_from('<IIH', kd, 48)
            if scratch or props != 9:
                raise ValueError(f'{name}: unsupported scratch/hidden user-SGPR features {props:#x}')
            if ((rsrc2 >> 15) & 511) not in (0, (lds + 511) // 512):
                raise ValueError(f'{name}: conflicting LDS resource encoding')
            rsrc2 |= ((lds + 511) // 512) << 15
            k = Kernel(name, self.symbols[name][1], rsrc1, rsrc2, 6, 4)
            k.validate(len(text))
            kernels.append(k)
            desc[name] = dict(kernarg_size=kernarg_size, declared_lds_bytes=lds,
                              entry_text_bytes=self.symbols[name][2],
                              descriptor_sha256=sha256(kd))
        if not kernels:
            raise ValueError('ELF contains no AMDHSA kernels')
        return Bundle(tuple(kernels), text), desc


def audit_assembly(assembly: str) -> dict:
    forbidden = []
    for no, line in enumerate(assembly.splitlines(), 1):
        instruction = line.strip().split(';', 1)[0].split('//', 1)[0].strip()
        # LLVM's -enable-ds128 feature controls b128 selection only. GFX7
        # b96 selection is independent, so audit both PS4-prohibited widths.
        if re.match(r'(flat_|ds_(?:read|write)_b(?:96|128)\b|scratch_)', instruction):
            forbidden.append(dict(line=no, instruction=instruction))
    if forbidden:
        raise ValueError(f'forbidden Bonaire instructions: {forbidden[:8]}')
    return dict(forbidden_instruction_count=0, assembly_sha256=sha256(assembly.encode()))


def verify_manifest(bundle: Bundle, manifest: dict, *, require_abi: bool = True) -> None:
    if manifest.get('format') != 'PKRN' or manifest.get('target') != 'gfx704':
        raise ValueError('manifest format/target mismatch')
    expected = bundle.manifest(compiler={})
    for key in ('bundle_sha256', 'text_sha256', 'text_bytes', 'kernel_count'):
        if manifest.get(key) != expected[key]:
            raise ValueError(f'manifest {key} mismatch')
    records = manifest.get('kernels', [])
    if len(records) != len(bundle.kernels):
        raise ValueError('manifest kernel table length mismatch')
    for k, rec in zip(bundle.kernels, records):
        for key, value in k.record().items():
            if rec.get(key) != value:
                raise ValueError(f'manifest kernel {k.name} {key} mismatch')
        if not require_abi:
            continue
        size = rec.get('kernarg_size')
        dims = rec.get('local_dims')
        interface = rec.get('interface')
        schema = rec.get('kernarg_schema')
        if not isinstance(size, int) or not 0 < size <= 65536:
            raise ValueError(f'{k.name}: explicit bounded kernarg size required')
        if not isinstance(dims, list) or len(dims) != 3 or any(type(d) is not int or d <= 0 for d in dims) or dims[0]*dims[1]*dims[2] > 1024:
            raise ValueError(f'{k.name}: invalid local dimensions')
        if not isinstance(interface, str) or not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+', interface):
            raise ValueError(f'{k.name}: numeric interface contract required')
        if not isinstance(schema, list):
            raise ValueError(f'{k.name}: explicit kernarg schema required')
        previous_end = 0
        for arg in schema:
            offset, length, kind = arg.get('offset'), arg.get('size'), arg.get('value_kind')
            if type(offset) is not int or type(length) is not int or offset < previous_end or offset + length > size:
                raise ValueError(f'{k.name}: overlapping/out-of-range kernarg')
            if kind == 'global_buffer':
                if length != 8 or offset % 8 or arg.get('address_space') != 'global':
                    raise ValueError(f'{k.name}: invalid GPU buffer binding')
            elif kind == 'by_value':
                if length not in (4,8) or offset % length:
                    raise ValueError(f'{k.name}: invalid scalar binding')
            else:
                raise ValueError(f'{k.name}: hidden/local argument unsupported')
            previous_end = offset + length


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('bundle', type=Path)
    p.add_argument('--manifest', type=Path)
    p.add_argument('--control', action='store_true')
    args = p.parse_args()
    try:
        bundle = Bundle.parse(args.bundle.read_bytes())
        if args.manifest:
            verify_manifest(bundle, json.loads(args.manifest.read_text()))
        if args.control and (sha256(bundle.encode()) != CONTROL_SHA256 or
                             sha256(bundle.text) != CONTROL_TEXT_SHA256 or
                             len(bundle.kernels) != 130 or len(bundle.text) != 411460):
            raise ValueError('control bundle differs from frozen identity')
        print(json.dumps(dict(kernel_count=len(bundle.kernels), text_bytes=len(bundle.text),
                              bundle_sha256=sha256(bundle.encode()), text_sha256=sha256(bundle.text))))
    except (ValueError, OSError, struct.error) as exc:
        p.exit(20, f'pkrn: {exc}\n')


if __name__ == '__main__':
    main()
