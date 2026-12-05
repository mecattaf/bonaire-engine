#!/usr/bin/env python3
"""Compile and bind the existing PTQ plus verbatim PQ2 CPU fixture oracle."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ('engines/bonsai27b/oracle.c', 'references/prism/dequant_oracle.c',
           'engines/bonsai27b/oracle-provenance.json')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    if a.out.exists() or a.out.with_suffix('.json').exists():
        p.error('new oracle output names required')
    source = ROOT/SOURCES[0]
    text = source.read_text()
    start = text.index('void dequantize_row_pq2_0(')
    body = text.index('{', start)
    end, depth = body+1, 1
    while depth:
        depth += (text[end] == '{')-(text[end] == '}')
        end += 1
    provenance = json.loads((ROOT/SOURCES[2]).read_text())
    if (hashlib.sha256(text[start:end].encode()).hexdigest() !=
            '64bf793bd5ba6661c6c93fd061611f8d5105896fcd7357b08821e795e343be79'
            or provenance['revision'] != '43f31f400c66dd44ce52a044119db77c271fed06'):
        raise ValueError('pinned verbatim PQ2 oracle function changed')
    compiler = Path(shutil.which('cc')).resolve()
    a.out.parent.mkdir(parents=True, exist_ok=True)
    command = [str(compiler), '-std=c11', '-O2', '-fPIC', '-shared', '-ffp-contract=off',
               '-fno-fast-math', str(source), '-lm', '-o', str(a.out.resolve())]
    subprocess.run(command, check=True)
    record = {'schema_version': 1, 'source_files': {s: sha(ROOT/s) for s in SOURCES},
              'binary_sha256': sha(a.out), 'command': command,
              'compiler': {'executable': str(compiler), 'sha256': sha(compiler),
                           'version': subprocess.check_output([str(compiler), '--version'], text=True).splitlines()[0]}}
    a.out.with_suffix('.json').write_text(json.dumps(record, indent=2)+'\n')
    print(json.dumps(record))


if __name__ == '__main__':
    main()
