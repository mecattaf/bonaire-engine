# SPDX-License-Identifier: GPL-3.0-only
"""Emit the demand batches consumed by loyal_bank_replay_test to stdout."""
import hashlib
from pathlib import Path
import sys

if __package__:
    from . import batches
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import batches


def feedback(raw):
    prompt, digest = batches.PINS['coding']
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError('coding trace identity')
    cache = batches.Cache()
    for row in batches.ordered(raw, prompt + 7):
        keys = [row[1]*256 + e for e in row[2:]]
        needed = [k for k in keys if k not in cache.gpu and k not in cache.hot and k not in cache.host]
        if cache.visit(row)[0] != len(needed):
            raise ValueError('cache miss disagreement')
        if row[0] >= prompt:
            for j in range(0, len(needed), 4):
                yield needed[j:j+4]


if __name__ == '__main__':
    for job in feedback(Path(sys.argv[1]).read_bytes()):
        print(len(job), *job)
