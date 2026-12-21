"""Cross-check native age32 metadata against the independent route replay."""
from array import array
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
SRC = Path('engines/loyal')
ROLES = HERE.parent / 'roles'


def main():
    report = json.loads((HERE / 'readback.json').read_text())
    fields = ('routes', 'file', 'gpu_hit', 'host_hit', 'uswc_read', 'uswc_write')
    checks = []
    with tempfile.TemporaryDirectory() as work:
        binary = Path(work) / 'tags'
        command = [os.environ.get('CC', 'cc'), '-std=c11', '-O2', '-Werror', '-Wall', '-Wextra',
                   '-pthread', '-I', SRC, HERE / 'tags.c', SRC / 'readers.c', '-o', binary]
        subprocess.run(command, check=True)
        for slots, result in report.items():
            for role, record in result['roles'].items():
                ids = array('I')
                for file in ('prefix', role):
                    for row in (ROLES / (file + '.jsonl')).read_text().splitlines():
                        for layer in json.loads(row):
                            ids.extend(layer)
                output = subprocess.check_output([binary, slots], input=ids.tobytes())
                actual = dict(zip(fields, map(int, output.split()), strict=True))
                expected = {'routes': len(ids) // 8}
                for key in fields[1:]:
                    expected[key] = sum(v.get(key, 0) for v in record['stream_age_32'].values())
                if expected != actual:
                    raise ValueError((role, slots, expected, actual))
                checks.append(dict(host_slots=int(slots), role=role, **actual))
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in
              (SRC / 'cache.c', SRC / 'cache.h', HERE / 'tags.c', HERE / 'tags.py')}
    return dict(checks=checks, source_sha256=hashes, console_qualified=False,
                scope='Native route metadata and four-byte tags only. No disk, GPU or weight payloads.')


if __name__ == '__main__':
    print(json.dumps(main(), indent=2))
