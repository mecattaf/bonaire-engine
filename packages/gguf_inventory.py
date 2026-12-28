#!/usr/bin/env python3
"""Bounded GGUF header inventory using HTTP range requests, stdlib only.

The HF LFS SHA-256 is a published identity, not a locally verified whole-file
digest. Header SHA-256 and tensor tables are measured separately.
"""
import argparse
import collections
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import urllib.parse
import urllib.request

TYPES = {0: ('F32', 1, 4), 1: ('F16', 1, 2), 2: ('Q4_0', 32, 18),
         6: ('Q5_0', 32, 22), 8: ('Q8_0', 32, 34), 10: ('Q2_K', 256, 84),
         11: ('Q3_K', 256, 110), 12: ('Q4_K', 256, 144),
         14: ('Q6_K', 256, 210), 30: ('BF16', 1, 2),
         34: ('TQ1_0', 256, 54), 35: ('TQ2_0', 256, 66),
         142: ('PQ2_0', 128, 34), 143: ('PTQ1_0', 128, 28)}
# Private GGML type IDs are validated against the pinned Prism source below;
# never silently interpret an unknown private ID as a standard type.


def range_read(url, offset, size):
    if offset < 0 or size <= 0 or size > 32 << 20:
        raise ValueError('invalid or unbounded HTTP range')
    req = urllib.request.Request(url, headers={'Range': f'bytes={offset}-{offset+size-1}'})
    with urllib.request.urlopen(req, timeout=60) as response:
        if response.status != 206:
            raise ValueError('server ignored bounded Range request')
        content_range = response.headers.get('Content-Range', '')
        m = re.fullmatch(r'bytes (\d+)-(\d+)/(\d+)', content_range)
        if not m or int(m[1]) != offset or int(m[2]) >= offset + size:
            raise ValueError('server returned wrong Content-Range')
        data = response.read(size + 1)
        if len(data) != int(m[2]) - offset + 1 or len(data) > size:
            raise ValueError('range body length mismatch')
        return data, int(m[3])


class Header:
    def __init__(self, data):
        self.data, self.pos = data, 0

    def read(self, fmt):
        fmt = '<' + fmt
        n = struct.calcsize(fmt)
        if self.pos + n > len(self.data):
            raise ValueError('GGUF header range truncated; request larger bounded header')
        values = struct.unpack_from(fmt, self.data, self.pos)
        self.pos += n
        return values[0] if len(values) == 1 else values

    def string(self):
        n = self.read('Q')
        if n > len(self.data) - self.pos:
            raise ValueError('GGUF string outside header')
        value = self.data[self.pos:self.pos+n].decode('utf-8')
        self.pos += n
        return value

    def value(self, typ, *, retain=True):
        if typ == 8:
            return self.string()
        if typ == 9:
            element, n = self.read('I'), self.read('Q')
            if n > 1 << 24 or element == 9:
                raise ValueError('invalid/nested GGUF array')
            start = self.pos
            values = []
            keep = retain and n <= 65536
            formats = {0:'B', 1:'b', 2:'H', 3:'h', 4:'I', 5:'i', 6:'f', 7:'?', 10:'Q', 11:'q', 12:'d'}
            if element in formats and not keep:
                size = struct.calcsize('<' + formats[element]) * n
                if size > len(self.data) - self.pos:
                    raise ValueError('GGUF array outside header')
                self.pos += size
            else:
                for _ in range(n):
                    value = self.value(element)
                    if keep:
                        values.append(value)
            if keep:
                return values
            return dict(count=n, element_type=element,
                        encoded_sha256=hashlib.sha256(self.data[start:self.pos]).hexdigest())
        try:
            return self.read({0:'B',1:'b',2:'H',3:'h',4:'I',5:'i',6:'f',7:'?',10:'Q',11:'q',12:'d'}[typ])
        except KeyError as exc:
            raise ValueError(f'unknown GGUF metadata type {typ}') from exc

    def inventory(self, file_bytes=None):
        if self.read('4s') != b'GGUF':
            raise ValueError('not a GGUF file')
        version, nt, nk = self.read('I'), self.read('Q'), self.read('Q')
        if version not in (2, 3) or nt > 100000 or nk > 100000:
            raise ValueError('unsupported/invalid GGUF header')
        metadata = {}
        for _ in range(nk):
            name, typ = self.string(), self.read('I')
            if name in metadata:
                raise ValueError('duplicate GGUF metadata key')
            metadata[name] = self.value(typ, retain=not name.startswith('tokenizer.'))
        tensors, names = [], set()
        for _ in range(nt):
            name, ndim = self.string(), self.read('I')
            if name in names or not 0 < ndim <= 4:
                raise ValueError('duplicate tensor or invalid tensor rank')
            names.add(name)
            dims = [self.read('Q') for _ in range(ndim)]
            typ, offset = self.read('I'), self.read('Q')
            if any(d == 0 for d in dims) or typ not in TYPES:
                raise ValueError(f'{name}: unsupported GGML type {typ} or zero dimension')
            codec, block, block_bytes = TYPES[typ]
            ne = math.prod(dims)
            if ne % block:
                raise ValueError(f'{name}: partial quant block')
            tensors.append(dict(name=name, dims=dims, ggml_type=typ, codec=codec,
                                offset=offset, bytes=ne // block * block_bytes))
        alignment = metadata.get('general.alignment', 32)
        if not isinstance(alignment, int) or alignment <= 0 or alignment & (alignment-1):
            raise ValueError('invalid GGUF alignment')
        data_start = (self.pos + alignment-1) // alignment * alignment
        end = data_start
        for t in sorted(tensors, key=lambda t:t['offset']):
            absolute = data_start + t['offset']
            if t['offset'] % alignment or absolute < end:
                raise ValueError('overlapping or misaligned GGUF tensors')
            end = absolute + t['bytes']
            t['absolute_offset'] = absolute
        if file_bytes is not None and end > file_bytes:
            raise ValueError('tensor table exceeds published file size')
        return dict(schema_version=1, version=version, tensor_count=nt,
                    metadata=metadata, tensors=tensors, data_offset=data_start,
                    parsed_header_bytes=self.pos, minimum_file_bytes=end,
                    file_bytes=file_bytes, header_sha256=hashlib.sha256(self.data[:data_start]).hexdigest(),
                    type_counts=dict(collections.Counter(t['codec'] for t in tensors)))


def hf_inventory(repo, revision, filename, *, header_bytes=16 << 20):
    if not re.fullmatch(r'[0-9a-f]{40}', revision):
        raise ValueError('full immutable HF commit required')
    api = f'https://huggingface.co/api/models/{repo}/tree/{revision}?recursive=true&expand=false'
    with urllib.request.urlopen(api, timeout=60) as response:
        tree = json.load(response)
    match = [f for f in tree if f.get('path') == filename]
    if len(match) != 1:
        raise ValueError('pinned file missing from HF tree')
    published = match[0]
    url = f'https://huggingface.co/{repo}/resolve/{revision}/{urllib.parse.quote(filename)}?download=true'
    data, total = range_read(url, 0, header_bytes)
    if total != published['size']:
        raise ValueError('HTTP file size disagrees with pinned HF tree')
    out = Header(data).inventory(total)
    out['source'] = dict(repo=repo, revision=revision, file=filename,
                         published_sha256=published.get('lfs', {}).get('oid'),
                         published_file_bytes=published['size'],
                         whole_file_digest_verified=False)
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo', required=True)
    p.add_argument('--revision', required=True)
    p.add_argument('--file', required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    try:
        out = hf_inventory(a.repo, a.revision, a.file)
        a.output.parent.mkdir(parents=True, exist_ok=True)
        a.output.write_text(json.dumps(out, indent=2) + '\n')
        print(json.dumps(dict(tensor_count=out['tensor_count'], type_counts=out['type_counts'], source=out['source'])))
    except (ValueError, OSError) as exc:
        p.exit(20, f'gguf_inventory: {exc}\n')


if __name__ == '__main__':
    main()
