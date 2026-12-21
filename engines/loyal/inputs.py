"""Split pinned Pack of Pups v2 vocabulary tables without altering any bits."""
import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path

from engines.loyal.plan import INPUT_ROW, INPUT_TABLE, REVISION
from engines.loyal.prepare import SUMS, shard

ROWS, CODES, SCALES = 248320, 2048, 32
SOURCE = 'embeddings.safetensors'
FILES = ('head.bin', 'inputs.bin', 'inputs.sha256')


def _parts(plane, name, rows):
    return (plane(name + '.s', 'F16', [rows * SCALES // 2]),
            plane(name + '.q', 'U8', [rows * CODES]))


def _write(folder, tables, rows):
    with (folder / 'head.bin').open('xb') as f:
        for buf, start, size in tables[0]:
            for i in range(0, size, 1 << 20):
                f.write(buf[start+i:start+min(size, i+(1 << 20))])
    (buf, scale, _), (_, code, _) = tables[1]
    with (folder / 'inputs.bin').open('xb') as data, (folder / 'inputs.sha256').open('xb') as sums:
        for i in range(rows):
            s, q = scale + i*SCALES, code + i*CODES
            row = buf[s:s+SCALES] + buf[q:q+CODES]
            data.write(row)
            sums.write(hashlib.sha256(row).digest())


def _check(folder, tables, rows):
    """Read back every byte, including the last scale/code of each plane."""
    with (folder / 'head.bin').open('rb') as f:
        for buf, start, size in tables[0]:
            for i in range(0, size, 1 << 20):
                n = min(size-i, 1 << 20)
                if f.read(n) != buf[start+i:start+i+n]:
                    raise ValueError('head plane differs from source')
        if f.read(1):
            raise ValueError('extra head bytes')
    (buf, scale, _), (_, code, _) = tables[1]
    with (folder / 'inputs.bin').open('rb') as data, (folder / 'inputs.sha256').open('rb') as sums:
        for i in range(rows):
            row = data.read(INPUT_ROW)
            if (row[:SCALES] != buf[scale:scale+SCALES] or row[SCALES:] != buf[code:code+CODES]
                    or hashlib.sha256(row).digest() != sums.read(32)):
                raise ValueError(f'input row {i} differs from source or digest')
            scale += SCALES
            code += CODES
        if data.read(1) or sums.read(1):
            raise ValueError('extra input or digest bytes')


def prepare(folder, out):
    manifest = (folder / 'SHA256SUMS').read_bytes()
    if hashlib.sha256(manifest).hexdigest() != SUMS:
        raise ValueError('wrong Pack of Pups v2 checksum manifest')
    checks = {name: h for h, name in (line.split('  ', 1) for line in manifest.decode().splitlines())}
    with (folder / SOURCE).open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != checks[SOURCE]:
            raise ValueError('wrong Pack of Pups vocabulary bytes')
    if ROWS * (SCALES + CODES) != INPUT_TABLE or INPUT_ROW != SCALES + CODES:
        raise ValueError('unexpected model vocabulary layout')
    with ExitStack() as stack:
        plane = shard(stack, folder / SOURCE)
        tables = [_parts(plane, name, ROWS) for name in
                  ('lm_head.weight', 'model.language_model.embed_tokens.weight')]
        out.mkdir(exist_ok=False)
        _write(out, tables, ROWS)
        _check(out, tables, ROWS)
    hashes = {}
    for name in FILES:
        with (out / name).open('rb') as f:
            hashes[name] = hashlib.file_digest(f, 'sha256').hexdigest()
    receipt = dict(revision=REVISION, source_sha256=checks[SOURCE], source_roundtrip=True,
                   verified_rows=ROWS, input_row_bytes=INPUT_ROW, input_scale_bytes=SCALES,
                   head_scale_bytes=ROWS * SCALES, head_code_bytes=ROWS * CODES,
                   file_bytes={name: (out / name).stat().st_size for name in FILES},
                   sha256=hashes, console_qualified=False, inference_supported=False)
    (out / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    print(json.dumps(prepare(args.source, args.output), indent=2))
