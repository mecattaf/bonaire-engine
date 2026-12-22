# SPDX-License-Identifier: GPL-3.0-only
"""Exact prefix reuse on the cold native and compact tool-selection probes."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import tempfile

from references.loyal_calculator import STOP
from references.loyal_memory import compact_calls as c, procedure as p, procedure_warm as w, tool_eval as t


def checked(folder, arm, source=Path('../source')):
    plan = hashlib.sha256(json.dumps(t.self_check(), sort_keys=True).encode()).hexdigest()
    header, *rows = map(json.loads, (folder/(arm+'.jsonl')).read_text().splitlines())
    if (header['binary'] != t.BINARY or header['plan_sha256'] != plan or
            header['console_qualified'] or len(rows) != len(t.CASES)):
        raise ValueError('wrong suite')
    if arm == 'tools':
        encode, tok = t.prompts(source)
        grade = t.score
    elif arm in ('compact-calls', 'clarified'):
        contract = c.CONTRACT if arm == 'compact-calls' else c.CLARIFIED
        if header['contract'] != contract:
            raise ValueError('contract mismatch')
        render, tok = c.render(source)
        def encode(case):
            return render(contract + case.question)
        grade = c.grade
    else:
        raise ValueError('unknown prompt')
    pairs = []
    for case, row in zip(t.CASES, rows, strict=True):
        ids = encode(case)
        run = row['run']
        text = tok.decode(run['ids'][:-1], skip_special_tokens=False)
        if (case.key != row['key'] or run['prompt'] != len(ids) or not run['completed']
                or run['ids'][-1] not in STOP or run['seed'] is not None
                or run['prompt_sha256'] != p.fingerprint(ids) or text != row['text']
                or grade(case, text) != row['grade']):
            raise ValueError('unmatched input or answer')
        pairs.append((ids, dict(row, name=case.key)))
    return pairs


def run(folder, arm):
    if (platform.node() != 'strix-coordinator' or p.sha(Path('test-branches')) != w.BINARY
            or p.sha(Path('../bank/receipt.json')) != p.BANK
            or p.sha(Path('../pages/receipt.json')) != p.PAGES):
        raise ValueError('verified lab assets required')
    pairs = checked(folder, arm)
    with tempfile.TemporaryDirectory(dir='.') as tmp:
        result = w.batch(pairs, Path(tmp))
    return dict(scope='One trusted batch. No dispatch. Strix synthetic admission.',
                console_qualified=False, arm=arm, binary=w.BINARY,
                cold_sha256=p.sha(folder/(arm+'.jsonl')), warm=result)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('arm', choices=('tools', 'compact-calls', 'clarified'))
    parser.add_argument('output', type=Path)
    opt = parser.parse_args()
    result = run(opt.folder, opt.arm)
    with opt.output.open('x') as out:
        print(json.dumps(result, indent=2, allow_nan=False), file=out)
