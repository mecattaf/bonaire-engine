"""Direct-mapped input row retention from Maple, tested on saved Pups token IDs."""
import argparse
from array import array
import subprocess
import json
from pathlib import Path


def simulate(ids, size):
    tags = [-1] * size
    fetched = 0
    for token in ids:
        if type(token) is not int or not 0 <= token < 248320:
            raise ValueError('bad token')
        if tags[token % size] != token:
            tags[token % size] = token
            fetched += 1
    return fetched


def study(folder, native=None):
    result = {}
    for name in ('implement', 'review', 'test', 'design'):
        data = json.loads((folder / f'{name}.json').read_text())
        ids = data['prefix_ids'] + data['suffix_ids'] + data['generated_ids']
        result[name] = dict(positions=len(ids), unique=len(set(ids)),
                            reads={n: simulate(ids, n) for n in (64, 128, 256, 384, 8192)})
        if native:
            count = int(subprocess.check_output([native], input=array('I', ids).tobytes()))
            if count != result[name]['reads'][384]:
                raise ValueError(f'native row count disagrees for {name}')
            result[name]['native_reads_384'] = count
    return dict(roles=result, bytes_per_entry=2080+4, console_qualified=False,
                scope='One cold direct-mapped cache per role. One verified read on a miss.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roles', type=Path)
    parser.add_argument('--native', type=Path)
    args = parser.parse_args()
    print(json.dumps(study(args.roles, args.native), indent=2))
