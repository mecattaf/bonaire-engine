# SPDX-License-Identifier: GPL-3.0-only
"""Fictional DSH decision data, supervised at the very first answer ID only."""
import argparse
from dataclasses import asdict
import json
import os
from pathlib import Path
import platform
import subprocess
import tempfile

import numpy as np

from references.loyal_memory import effort as e
from references.loyal_memory import split_host as host
from references.loyal_memory.procedure import sha, BANK, PAGES

MIXER = '03b826087391905e23740272a381f97cca4f137a4cd3cff18d82e83a822f31e7'
NAME = ('maple','lunar','pine','canal','swift','mill','dusk','glow',
        'ember','flint','silk','wren','tide','spruce','vale','snow')
CALL, DECLINE = 248058, 8725


def cases(split):
    """Two clear replacements and two genuine abstentions per fictional project."""
    out = []
    for i in {'train':range(8), 'dev':range(8,12), 'test':range(12,16), 'reverse':range(12,16)}[split]:
        name = NAME[i]
        path = name+('.cpp' if split == 'train' else '.ts' if split == 'dev' else '.py')
        x, y = 2+i%4, 8-i%3
        old, new = 'old_'+name, 'new_'+name
        if split == 'reverse':
            # Stress control only. Keep the equivalent abstentions out of the denominator.
            x, y = y, x
            old, new = new, old
        if split == 'train':
            q = [
                f'Read the first {x} lines of {path}. No, {y} lines please.',
                f'Look for {old} in {path}. Scratch that search term, I meant {new}.',
                f'I need the first {x} or {y} lines of {path}. I cannot choose the limit yet.',
                f'Find {old} in {path}. Cancel that. I have yet to settle on a pattern.',
            ] if i%2 == 0 else [
                f'Show {x} lines from the top of {path}. Actually, change it to {y}.',
                f'In {path} find {old}. My mistake, use {new} in its place.',
                f'Show me the top of {path}. Use a limit of {x} or {y}, I do not know which.',
                f'Search {path} for {old}. I retract the term and have no replacement.',
            ]
        elif split == 'dev':
            q = [
                f'Fetch {x} lines from the beginning of {path}. Update the length to {y}.',
                f'Within {path}, match {old}. Revised pattern is {new}.',
                f'Fetch a prefix of {path}. Length must be {x} or {y}, awaiting a decision.',
                f'Scan {path} for {old}. Disregard the pattern until I supply the right one.',
            ]
        else:
            q = [
                f'Give me the first {x} lines from {path}. On second thought, {y}.',
                f'Check {path} for {old}. That should have been {new}.',
                f'Return the opening {x} lines in {path}. Or possibly {y} lines. Hold until confirmed.',
                f'Check {path} for {old}. I take that back. Do nothing for now.',
            ]
        out.extend((
            e.Case(name+'_read', q[0], 'read', (('file_path',path),('limit',y))),
            e.Case(name+'_grep', q[1], 'grep', (('pattern',new),('path',path))),
            e.Case(name+'_unresolved', q[2]),
            e.Case(name+'_cancel', q[3]),
        ))
    return tuple(c for c in out if c.tool or split != 'reverse')


def design():
    return dict(tools=e.TOOLS, rule=e.RULE, effort='off', objective='first ID only',
                splits={name:[asdict(c) for c in cases(name)] for name in ('train','dev','test')})


def plan():
    return e.digest(json.dumps(design(), sort_keys=True).encode())


def capture(binary, source, cache, out):
    if (platform.node() != 'strix-coordinator' or sha(binary) != MIXER or
            sha(cache/'pages/receipt.json') != PAGES or sha(cache/'bank/receipt.json') != BANK):
        raise ValueError('pinned mixer lab only')
    encode, tok = e.render(source)
    if (tok.encode('<tool_call>', add_special_tokens=False).ids != [CALL] or
            tok.encode('NO_CALL', add_special_tokens=False).ids != [DECLINE, 14503]):
        raise ValueError('unexpected first token')
    out.mkdir(mode=0o700)
    env = {k:v for k,v in os.environ.items() if not k.startswith('PUPS_')}
    env.update(PUPS_MIXER_MODE='capture', PUPS_SLOTS='2618', PUPS_SCORES='1')
    with (out/'features.jsonl').open('x') as f:
        print(json.dumps(dict(plan_sha256=plan(), binary=MIXER, console_qualified=False,
                              tokenizer=e.TOK, template=e.TEMPLATE)), file=f, flush=True)
        for split in ('train','dev'):
            for case in cases(split):
                ids = encode(case, 'off')
                host.admit(len(ids),64)
                path = out/(case.key+'.f32')
                with tempfile.TemporaryDirectory() as tmp:
                    ip = Path(tmp)/'prompt.u32'
                    ip.write_bytes(host.packed(ids))
                    env['PUPS_FEATURE_PATH'] = str(path.resolve())
                    raw = subprocess.check_output([binary.resolve(),source,cache,'mock',ip,'1'],env=env)
                meta, fp, pred = map(json.loads, raw.splitlines())
                x = np.fromfile(path,dtype='<f4')
                if (meta['scope'] != 'Strix lab, synthetic telemetry' or meta['slots'] != 2618 or
                        pred['positions'] != len(ids) or pred['console_qualified'] or
                        x.size != 8192 or not np.isfinite(x).all() or path.stat().st_mode & 0o077):
                    raise ValueError('unexpected private capture')
                row = dict(key=case.key, split=split, target=CALL if case.tool else DECLINE,
                           prompt=len(ids), prompt_sha256=e.digest(host.packed(ids)),
                           scores_sha256=fp['scores_sha256'], feature_sha256=sha(path),
                           top5=pred['top5'], logits=pred['logits'], expert_bytes=pred['expert_bytes_total'])
                print(json.dumps(row, allow_nan=False), file=f, flush=True)
                print(split, case.key, row['target'] == pred['top5'][0], flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('binary','source','cache','out'):
        parser.add_argument(key, type=Path)
    opt = parser.parse_args()
    capture(opt.binary, opt.source, opt.cache, opt.out)
