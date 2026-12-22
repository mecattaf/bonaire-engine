# SPDX-License-Identifier: GPL-3.0-only
"""Fill a real Loyal v2 chat template including tool history. No filesystem tool is executed."""
import argparse
import json
import os
from pathlib import Path
import platform
import subprocess
import tempfile

from references.loyal_calculator import pinned, TEMPLATE, TOK
from references.loyal_memory.effort import TOOLS, digest
from references.loyal_memory.procedure import BINARY, BANK, PAGES, sha
from references.loyal_memory import split_host as host

TARGET = dict(file_path='src/colors.ts', offset=3, limit=2)
ASK = 'Read the matching line for green and the line directly after it. Use one read call, no prose.'


def history():
    prior = dict(name='grep', arguments='{"pattern":"green","path":"src","include":"*.ts"}')
    prior['arguments'] = host.argument_object(prior['arguments'])
    return [dict(role='user', content='Locate green in TypeScript files below src.'),
            dict(role='assistant', content='', tool_calls=[dict(id='g1', type='function', function=prior)]),
            dict(role='tool', tool_call_id='g1', content='Found 1 match\n\nsrc/colors.ts\nLine 3: export const green = 3')]


def renderer(source):
    from jinja2 import Environment
    from tokenizers import Tokenizer
    tok = Tokenizer.from_str(pinned(source/'tokenizer.json', TOK))
    env = Environment()
    env.policies['json.dumps_kwargs'] = {'sort_keys':False, 'ensure_ascii':False}
    tpl = env.from_string(pinned(source/'chat_template.jinja', TEMPLATE))
    def encode(messages, tools=TOOLS):
        raw = tpl.render(messages=messages, tools=tools, reasoning_effort='off', add_generation_prompt=True)
        return tok.encode(raw, add_special_tokens=False).ids
    return encode, tok


def fixture(encode, target):
    prefix = history()
    def make(filler):
        return encode(prefix+[dict(role='user', content=filler+ASK)])
    if not target:
        return make('')
    # Deterministic decoy text is part of the rendered user request.
    # The target file and line occur only in the earlier tool response.
    lines = [f'check {i} case {(37*i+17)%991} ok\n' for i in range(2200)]
    def pad(n, words=0):
        return ('Unrelated test log follows.\n'+''.join(lines[:n])+'End of log.'+' ok'*words+'\n')
    lo, hi = 0, len(lines)
    while hi-lo > 1:
        mid = (hi+lo)//2
        if len(make(pad(mid))) <= target:
            lo = mid
        else:
            hi = mid
    gap = target - len(make(pad(lo)))
    if not 0 <= gap < 32:
        raise ValueError('invalid padding')
    ids = make(pad(lo, gap))
    if len(ids) != target:
        raise ValueError('length mismatch')
    return ids


def window(opt):
    if (platform.node() != 'strix-coordinator' or sha(opt.binary) != BINARY or
            sha(opt.cache/'bank/receipt.json') != BANK or sha(opt.cache/'pages/receipt.json') != PAGES):
        raise ValueError('isolated Strix lab and pinned assets required')
    encode, tok = renderer(opt.source)
    plan = [fixture(encode,x) for x in (0, 2048, 4096, 16320)]
    with opt.out.open('x') as out:
        print(json.dumps(dict(scope='Strix lab socket pair. No console, service or tool dispatch.',
                              binary=BINARY, tokenizer=TOK, template=TEMPLATE, console_qualified=False,
                              output_limit=64, model=host.REVISION, slots=2618,
                              empty_tools=len(encode([dict(role='user',content=ASK)], [])),
                              tools=len(encode([dict(role='user',content=ASK)])),
                              lengths=list(map(len,plan)))), file=out, flush=True)
        for ids in plan:
            record = {}
            def generate(received, limit):
                if received != ids or limit != 64:
                    raise ValueError('wire mismatch')
                env = {k:v for k,v in os.environ.items() if not k.startswith('PUPS_')}
                env.update(PUPS_SLOTS='2618', PUPS_SCORES='1')
                with tempfile.TemporaryDirectory() as tmp:
                    path = Path(tmp)/'input.u32'
                    path.write_bytes(host.packed(received))
                    output = subprocess.check_output([opt.binary.resolve(), opt.source, opt.cache,
                                                      'mock', path, str(limit)], env=env)
                meta, *events = map(json.loads, output.splitlines())
                rows = [r for r in events if 'top5' in r]
                scores = [r['scores_sha256'] for r in events if 'scores_sha256' in r]
                if (meta['scope'] != 'Strix lab, synthetic telemetry' or meta['slots'] != 2618 or
                        not 1 <= len(rows) <= limit or len(rows) != len(scores) or
                        any(r['positions'] != len(ids)+i or r['console_qualified'] for i,r in enumerate(rows))):
                    raise ValueError('invalid model output')
                first, last = rows[0], rows[-1]
                record.update(prompt=len(ids), prompt_sha256=digest(host.packed(ids)),
                              request_bytes=host.REQUEST.size+4*len(ids), reply_bytes=host.RESPONSE.size+4*len(rows),
                              output=len(rows), peak_kib=last['peak_kib'], expert_bytes=last['expert_bytes_total'],
                              engram_bytes=last['engram_bytes_total'], scores_sha256=digest(''.join(scores).encode()),
                              prefill_ms=first['step_ms'], decode_ms=round(sum(r['step_ms'] for r in rows[1:]),3))
                return 0, [r['top5'][0] for r in rows]
            try:
                reply = host.exchange(ids, 64, generate)
            except ValueError as exc:
                if str(exc) != 'truncation or premature stop' or record.get('output') != 64:
                    raise
                grade = 'truncated'
            else:
                try:
                    got = host.parse_read(tok.decode(reply[:-1], skip_special_tokens=False))
                    grade = 'pass' if got == TARGET else 'wrong_arguments'
                except ValueError:
                    grade = 'format'
            record['grade'] = grade
            print(json.dumps(record, allow_nan=False), file=out, flush=True)
            print(len(ids), grade, record['expert_bytes'], flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('binary', 'source', 'cache', 'out'):
        parser.add_argument(key, type=Path)
    window(parser.parse_args())
