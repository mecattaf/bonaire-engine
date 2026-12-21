"""Run negative tests on Strix with a private sparse file and test-linked wrappers only."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('candidate', 'lab', 'bank', 'pages', 'traces'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    if platform.node() != 'strix-coordinator':
        raise SystemExit('Strix-only failure tests')
    result = {}

    def reject(name, status, binary, folder, kind='bank', trace=None, profile=None, hot=False,
               backend='posix', mode='random'):
        env = os.environ.copy()
        if hot:
            env['TEST_HOT'] = '1'
        trace = trace or args.traces / f'implement.{kind}'
        argv = [binary, folder, kind, trace, 'mock', backend, mode, '2']
        if profile:
            argv.append(profile)
        trial = subprocess.run(argv, capture_output=True, env=env)
        if trial.returncode != status or trial.stdout:
            raise ValueError(f'{name} returned {trial.returncode} with {trial.stdout!r} {trial.stderr!r}')
        result[name] = trial.returncode

    with tempfile.TemporaryDirectory(dir='/tmp') as tmp:
        root = Path(tmp)
        reject('missing_lease', 40, args.candidate, args.bank)
        reject('aio_invalid_buffered', 2, args.candidate, args.bank, backend='aio')
        reject('aio_missing_lease', 40, args.candidate, args.bank, backend='aio', mode='direct')
        reject('temperature_at_cutoff', 40, args.lab, args.bank, hot=True)
        reject('non_nfs_profile', 9, args.lab, args.bank, profile='nfs-model')
        trace = root / 'malformed'
        trace.write_bytes(bytes(40))
        reject('invalid_trace', 3, args.lab, args.bank, trace=trace)
        for folder, kind, name, size, table in (
                (args.bank, 'bank', 'experts.bin', 10240*850688, 'slots.sha256'),
                (args.pages, 'pages', 'engram.bin', 1081216*4096, 'pages.sha256')):
            with (root / name).open('xb') as f:
                f.truncate(size)  # sparse zeros, no donor payload copied
            shutil.copyfile(folder / table, root / table)
            reject(kind + '_digest_mismatch', 6, args.lab, root, kind)
            for backend in ('aio', 'aio-overlap'):
                reject(kind + '_' + backend + '_digest_mismatch', 6, args.lab, root, kind,
                       backend=backend, mode='direct')
            with (root / table).open('r+b') as f:
                byte = f.read(1)[0]
                f.seek(0)
                f.write(bytes([byte ^ 1]))
            reject(kind + '_bad_table_root', 4, args.lab, root, kind)
    print(json.dumps(dict(candidate_sha256=hashlib.sha256(args.candidate.read_bytes()).hexdigest(),
                          kernel=platform.release(), rejection_exit_codes=result,
                          console_qualified=False,
                          scope='Real candidate invalid mode and missing lease. Other tests use Strix synthetic '
                                'telemetry and a test-only binary with wrappers.'), indent=2))


if __name__ == '__main__':
    main()
