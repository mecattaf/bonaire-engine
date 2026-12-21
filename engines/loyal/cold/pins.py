"""Reproduce the cold loader's ordered chunk roots from verified Pups v2."""
import argparse
import hashlib
import json
from pathlib import Path

from engines.loyal.prepare import SUMS
from engines.loyal.plan import REVISION

HEAD = "a6db948ba7cb1d5dccaba63ca3efbef44b07e0ecb86dad3c565a6e5acc0ebd92"
CHUNK = 1 << 20


def pin(path, expected):
    whole, root = hashlib.sha256(), hashlib.sha256()
    size = 0
    with path.open('rb') as f:
        while chunk := f.read(CHUNK):
            size += len(chunk)
            whole.update(chunk)
            root.update(hashlib.sha256(chunk).digest())
    if whole.hexdigest() != expected:
        raise ValueError(f'wrong source checksum for {path.name}')
    return dict(bytes=size, sha256=expected, root=root.hexdigest())


def pins(source, emb):
    manifest = (source / 'SHA256SUMS').read_bytes()
    if hashlib.sha256(manifest).hexdigest() != SUMS:
        raise ValueError('wrong Pack of Pups v2 checksum manifest')
    checks = {name: h for h, name in (line.split('  ', 1) for line in manifest.decode().splitlines())}
    files = {name: pin(source / name, checks[name]) for name in ('shared.safetensors', 'small.safetensors')}
    files['head.bin'] = pin(emb / 'head.bin', HEAD)
    return dict(revision=REVISION, chunk_bytes=CHUNK, files=files)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('emb', type=Path)
    args = parser.parse_args()
    print(json.dumps(pins(args.source, args.emb), indent=2))
