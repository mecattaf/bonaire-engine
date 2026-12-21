"""Generate the native v2 descriptor table on compute, without emitting weights."""
import hashlib
import json
from pathlib import Path
import sys

HEADERS = {
    'shared': '4307b3540042c110fb485e6de3c5c5913d820e7ca07c5b4e2f9bd6954ec3d8f8',
    'small': '0377031c68d44b9bf0340c17f9e95a83eac2b8cb7fb26d1e54a994434413dbc5',
}


def descriptors(source):
    meta = (source / 'pack.json').read_bytes()
    if hashlib.sha256(meta).hexdigest() != '048334d6b7a723d9db3a65e4144795882855d3b39f3005f2f40fb781df437520':
        raise ValueError('wrong pack.json')
    shapes = json.loads(meta)['shapes']
    for name, digest in HEADERS.items():
        with (source / (name + '.safetensors')).open('rb') as f:
            size = f.read(8)
            header = size + f.read(min(150000, int.from_bytes(size, 'little')))
            if hashlib.sha256(header).hexdigest() != digest:
                raise ValueError('unexpected header')
        tensors = json.loads(header[8:])
        for key, desc in sorted(tensors.items()):
            if key.endswith('.s'):
                continue
            offset = len(header) + desc['data_offsets'][0]
            scale = 0
            if desc['dtype'] == 'U8':
                scale = len(header) + tensors[key[:-2] + '.s']['data_offsets'][0]
                key = key[:-2]
            dims = shapes[key]
            rows = dims[0]
            width = 1
            for dim in dims[1:]:
                width *= dim
            yield key.removeprefix('model.language_model.'), offset, scale, rows, width


if __name__ == '__main__':
    for record in descriptors(Path(sys.argv[1])):
        print('    {"%s", %d, %d, %d, %d},' % record)
