#!/usr/bin/env python3
"""Direct PKRN byte inspection with pinned CLRX; never executes GPU code.

Require complete, contiguous, byte-checked disassembly and exact reassembly.
This establishes an instruction-policy result, not numerical/device parity.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import tempfile

from pkrn import Bundle

CLRX_REPOSITORY = 'https://github.com/CLRX/CLRX-mirror'
CLRX_REVISION = 'fb8fbf972e19ea1fb1f7a9c8d84fdef1bf7cc3df'
CLRX_SOURCE_SRI = 'sha256-VDg31MEzEy/klU/leXLRslCYnPgR51nl6vdNXZkW3g8='


def sha(data):
    return hashlib.sha256(data).hexdigest()


def inspect_disassembly(text, raw, entries):
    cursor = 0
    starts = set()
    counts = Counter()
    forbidden = []
    for line in text.splitlines():
        value = line.strip()
        if (not value or value.startswith('/* Disassembling ')
                or value in ('.rawcode', '.gpu Bonaire', '.text')
                or re.fullmatch(r'\.L[0-9]+_[0-9]+:', value)):
            continue
        match = re.fullmatch(
            r'/\*([0-9a-f]{12}): ([0-9a-f ]+)\*/\s+([a-z][a-z0-9_]*)\s*(.*)', value)
        if not match:
            raise ValueError('unknown instruction or unapproved disassembly directive')
        address = int(match[1], 16)
        words = match[2].split()
        if not words or any(not re.fullmatch(r'[0-9a-f]{8}', w) for w in words):
            raise ValueError('invalid instruction word display')
        data = b''.join(struct.pack('<I', int(word, 16)) for word in words)
        if address != cursor or raw[address:address + len(data)] != data:
            raise ValueError('disassembly has a gap, overlap or changed byte')
        starts.add(address)
        cursor += len(data)
        mnemonic = match[3]
        counts[mnemonic] += 1
        if mnemonic.startswith(('flat_', 'scratch_')) or mnemonic in {
                'ds_read_b96', 'ds_write_b96', 'ds_read_b128', 'ds_write_b128'}:
            forbidden.append({'offset': address, 'mnemonic': mnemonic})
    if cursor != len(raw) or not counts:
        raise ValueError('disassembly does not cover every text byte')
    if any(entry not in starts for entry in entries):
        raise ValueError('kernel entry does not start on a decoded instruction')
    return {
        'covered_bytes': cursor, 'instruction_count': sum(counts.values()),
        'mnemonic_counts': dict(sorted(counts.items())),
        'forbidden_instructions': forbidden,
        'instruction_policy_pass': not forbidden,
    }


def inspect_tool_package(disassembler, assembler):
    """Bind installed tool bytes to declared package metadata and hashes.

    These checks do not independently attest Git source or a Nix derivation.
    A separately reviewed build receipt supplies that provenance boundary.
    Manual tools may produce inspection evidence, never a packaged pass.
    """
    tools = {'clrxdisasm': disassembler.resolve(), 'clrxasm': assembler.resolve()}
    prefixes = {tool.parent.parent for tool in tools.values()}
    if len(prefixes) != 1:
        return {'tool_manifest_verified': False, 'declared_source_matches_pin': False,
                'reason': 'manual tools do not share an installed package prefix'}
    prefix = prefixes.pop()
    if (prefix.parent != Path('/nix/store')
            or not re.fullmatch(r'[a-z0-9]{32}-clrx-.+', prefix.name)):
        return {'tool_manifest_verified': False, 'declared_source_matches_pin': False,
                'reason': 'manual tool paths are outside the declared Nix package'}
    if any(tool.parent != prefix / 'bin' or tool.name != name for name, tool in tools.items()):
        raise ValueError('packaged CLRX tools must resolve to their literal installed binary names')
    manifest_path = prefix / 'share/clrx/source.json'
    sums_path = prefix / 'share/clrx/SHA256SUMS'
    manifest_bytes, sums_bytes = manifest_path.read_bytes(), sums_path.read_bytes()
    if len(manifest_bytes) > 65536 or len(sums_bytes) > 4096:
        raise ValueError('unbounded CLRX package provenance')
    manifest = json.loads(manifest_bytes)
    if (not isinstance(manifest, dict)
            or manifest.get('repository') != CLRX_REPOSITORY
            or manifest.get('revision') != CLRX_REVISION
            or manifest.get('source_sri') != CLRX_SOURCE_SRI
            or manifest.get('compiler_version') != '21.1.8'):
        raise ValueError('CLRX package source/compiler differs from the reviewed pin')
    hashes = {}
    for line in sums_bytes.decode('ascii').splitlines():
        match = re.fullmatch(r'([0-9a-f]{64})  (bin/clrxasm|bin/clrxdisasm)', line)
        if not match or match[2] in hashes:
            raise ValueError('CLRX package checksum manifest is malformed or duplicated')
        hashes[match[2]] = match[1]
    if set(hashes) != {'bin/clrxasm', 'bin/clrxdisasm'}:
        raise ValueError('CLRX package checksum manifest omits a required binary')
    for name, tool in tools.items():
        if sha(tool.read_bytes()) != hashes['bin/' + name]:
            raise ValueError('CLRX installed binary differs from its post-fixup checksum')
    return {'tool_manifest_verified': True, 'declared_source_matches_pin': True,
            'provenance_limit': 'Manifest consistency only; independent Nix build/source attestation is separate',
            'prefix': str(prefix),
            'manifest_path': str(manifest_path), 'manifest_sha256': sha(manifest_bytes),
            'checksums_path': str(sums_path), 'checksums_sha256': sha(sums_bytes),
            'source': manifest, 'binary_sha256': hashes}


def audit(bundle_path, disassembler, assembler, output):
    output.mkdir(parents=True, exist_ok=False)
    receipt = {
        'format': 'BONAIRE-DIRECT-ISA-AUDIT-1', 'status': 'incomplete',
        'target': 'gfx704-bonaire', 'bundle_sha256': None,
        'contains_gpu_execution': False,
        'console_qualified': False,
        'tools': {},
    }
    try:
        source_paths = [Path(__file__).resolve(), Path(__file__).resolve().with_name('pkrn.py'),
                        Path(__file__).resolve().with_name('clrx.nix')]
        receipt['audit_sources'] = {str(path): sha(path.read_bytes()) for path in source_paths}
        data = bundle_path.read_bytes()
        bundle = Bundle.parse(data)
        receipt.update(bundle_sha256=sha(data), text_sha256=sha(bundle.text),
                       kernel_count=len(bundle.kernels), text_bytes=len(bundle.text))
        disassembler, assembler = disassembler.resolve(), assembler.resolve()
        receipt['tool_package'] = inspect_tool_package(disassembler, assembler)
        for name, tool in [('disassembler', disassembler), ('assembler', assembler)]:
            receipt['tools'][name] = {
                'path': str(tool),
                'binary_sha256': sha(tool.read_bytes()),
                'version': subprocess.check_output([str(tool), '--version'], text=True).strip(),
            }
        with tempfile.TemporaryDirectory(prefix='bonaire-isa-') as scratch:
            scratch = Path(scratch)
            raw, assembly, rebuilt = [scratch / n for n in ('text.raw', 'text.s', 'rebuilt.raw')]
            raw.write_bytes(bundle.text)
            command = [str(disassembler), '--raw', '-g', 'Bonaire', '--hexcode', raw.name]
            result = subprocess.run(command, cwd=scratch, capture_output=True, text=True, check=True)
            (output / 'disassembler.stderr').write_text(result.stderr)
            (output / 'disassembly.s').write_text(result.stdout)
            if result.stderr.strip():
                raise ValueError('CLRX disassembler emitted a diagnostic; inspect stderr')
            inspection = inspect_disassembly(result.stdout, bundle.text,
                                             [k.entry for k in bundle.kernels])
            receipt.update(inspection)
            receipt['disassembly_sha256'] = sha(result.stdout.encode())
            assembly.write_text(result.stdout)
            command = [str(assembler), '-b', 'raw', '-g', 'Bonaire', '-o', rebuilt.name, assembly.name]
            result = subprocess.run(command, cwd=scratch, capture_output=True, text=True, check=True)
            (output / 'assembler.stderr').write_text(result.stderr)
            if result.stderr.strip() or result.stdout.strip():
                raise ValueError('CLRX assembler emitted a diagnostic; inspect stderr')
            receipt['roundtrip_byte_exact'] = rebuilt.read_bytes() == bundle.text
            if not receipt['roundtrip_byte_exact']:
                raise ValueError('CLRX reassembly changes the shipped text bytes')
            if receipt['instruction_policy_pass']:
                receipt['status'] = 'pass' if receipt['tool_package']['tool_manifest_verified'] else 'inspection-only'
            else:
                receipt['status'] = 'fail'
        if receipt['audit_sources'] != {str(path): sha(path.read_bytes()) for path in source_paths}:
            raise ValueError('audit source changed during inspection')
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        receipt['status'] = 'fail'
        receipt['error'] = str(error)
    (output / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle', type=Path)
    parser.add_argument('--disassembler', type=Path, required=True)
    parser.add_argument('--assembler', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    receipt = audit(args.bundle, args.disassembler.resolve(), args.assembler.resolve(), args.out)
    print(json.dumps({key: receipt[key] for key in ('status', 'bundle_sha256', 'console_qualified')}))
    return 0 if receipt['status'] == 'pass' else 1


if __name__ == '__main__':
    raise SystemExit(main())
