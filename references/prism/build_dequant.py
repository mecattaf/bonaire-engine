#!/usr/bin/env python3
"""Build the pinned Prism PTQ codec oracle for offline I/O qualification."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    source = Path(__file__).with_name('dequant_oracle.c')
    compiler = Path(shutil.which('cc')).resolve()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    command = [str(compiler), '-O2', '-fPIC', '-shared', '-ffp-contract=off', '-fno-fast-math',
               str(source.resolve()), '-lm', '-o', str(args.output.resolve())]
    subprocess.run(command, check=True)
    record = {'schema_version': 1, 'source_sha256': digest(source),
              'binary_sha256': digest(args.output), 'command': command,
              'compiler': {'executable': str(compiler), 'sha256': digest(compiler),
                           'version': subprocess.check_output([str(compiler), '--version'], text=True).splitlines()[0]}}
    dependencies = subprocess.check_output(['ldd', str(args.output.resolve())], text=True)
    libm = [Path(line.split('=>', 1)[1].split()[0]) for line in dependencies.splitlines()
            if 'libm.so' in line and '=>' in line]
    if len(libm) != 1:
        raise ValueError('exactly one runtime libm must be recorded')
    record['libm'] = {'path': str(libm[0]), 'sha256': digest(libm[0])}
    args.output.with_suffix('.json').write_text(json.dumps(record, sort_keys=True, indent=2) + '\n')
    print(json.dumps(record))


if __name__ == '__main__':
    main()
