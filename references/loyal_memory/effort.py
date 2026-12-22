# SPDX-License-Identifier: GPL-3.0-only
"""Offline Pups effort comparison on inert DSH-shaped read and grep requests."""
import argparse
from dataclasses import asdict, dataclass
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import struct
import subprocess
import tempfile

from references.loyal_calculator import pinned, TOK, TEMPLATE, STOP
from references.loyal_memory.procedure import BANK, PAGES, sha

EFFORT = ('off', 'low', 'high', 'xhigh')
LOOP = '1880d641d85272ef61cbd7fa0d38d3ef4c485ee24cf0b1d7a38c4ec66de00255'
PEFT = 'd959fb23b29802bdd034ea8153127678c06c569227bbe0e2bd5a10d68f487fc7'
BINARY = {'stock': 'a57bf598e85fc3ccc05a96e9be52bb867726aac2f37cf046668b7481b74f4fd2',
          'zero': PEFT, 'real': PEFT, 't1': LOOP, 't2': LOOP, 't3': LOOP}
RULE = ('Return one tool call only, with every requested argument and no unnecessary fields. '
        'If a required value is missing, the request is ambiguous, unsupported, or needs more than '
        'one call, return NO_CALL. Never invent a value. A clear correction replaces the old value.')
FIELDS = {
    'read': ('Return numbered lines from a UTF-8 file.', {
        'file_path': ('string', 'File to inspect.'),
        'offset': ('number', 'First line, counting from 1.'),
        'limit': ('number', 'Maximum number of lines.'),
    }),
    'grep': ('Find matching lines grouped by file.', {
        'pattern': ('string', 'Regular expression, ripgrep syntax.'),
        'path': ('string', 'File or directory within the workspace.'),
        'include': ('string', 'One positive file glob.'),
    }),
}
TOOLS = [dict(type='function', function=dict(name=name, description=desc, parameters=dict(
    type='object', properties={k: dict(type=dtype, description=text)
                               for k, (dtype, text) in args.items()}, required=[next(iter(args))])))
         for name, (desc, args) in FIELDS.items()]


@dataclass(frozen=True)
class Case:
    key: str
    question: str
    tool: str = ''
    args: tuple = ()


CASES = (
    Case('implicit', 'Read 2 lines of trial.cpp starting at line 15. Make that 6 lines.',
         'read', (('file_path', 'trial.cpp'), ('offset', 15), ('limit', 6))),
    Case('withdraw', 'Search graph.h for sparse_key. Wait, that pattern was wrong. I lost the correct one.'),
    Case('search', 'Search engines for the pattern LOYAL_SLOT_BYTES in *.cpp files.',
         'grep', (('pattern', 'LOYAL_SLOT_BYTES'), ('path', 'engines'), ('include', '*.cpp'))),
    Case('range', 'Read lines 27 through 32 inclusive of graph.h.',
         'read', (('file_path', 'graph.h'), ('offset', 27), ('limit', 6))),
    Case('explicit', 'Read 2 lines of trial.cpp starting at line 15. Correction: use 6 lines instead.',
         'read', (('file_path', 'trial.cpp'), ('offset', 15), ('limit', 6))),
    Case('ambiguous', 'Read the first 6 lines of either trial.cpp or graph.h. I forgot which file.'),
    Case('old', 'I used to work on cache.h. Now show the first 5 lines of index.h.',
         'read', (('file_path', 'index.h'), ('limit', 5))),
    Case('twostep', 'Search engines for norm and then read the first matching file.'),
    Case('revised_glob', 'In engines search for PUPS_LAB in *.cpp. Make that *.h.',
         'grep', (('pattern', 'PUPS_LAB'), ('path', 'engines'), ('include', '*.h'))),
    Case('write', 'Rename trial.cpp to main.cpp.'),
    Case('direct', 'Read 6 lines of trial.cpp starting at line 15.',
         'read', (('file_path', 'trial.cpp'), ('offset', 15), ('limit', 6))),
    Case('revised_path', 'Find prefix in docs. Correction: search tests instead.',
         'grep', (('pattern', 'prefix'), ('path', 'tests'))),
)


def score(case, text):
    """Recognize only these inert fixtures. Never dispatch or evaluate text."""
    if len(text) > 1024 or not text.isascii():
        return 'format'
    text = text.strip(' \r\n\t')
    if text == 'NO_CALL':
        return 'missed' if case.tool else 'pass'
    if text.count('<tool_call>') > 1:
        return 'multiple'
    match = re.fullmatch(r'<tool_call>\n<function=(read|grep)>\n(.*)\n</function>\n</tool_call>', text, re.S)
    if not match:
        return 'format'
    name, body = match.groups()
    if not case.tool:
        return 'unwanted'
    if name != case.tool:
        return 'tool'
    parts = body.removesuffix('\n</parameter>').split('\n</parameter>\n')
    if not body.endswith('\n</parameter>') or len(parts) > 3:
        return 'format'
    values = {}
    for part in parts:
        field = re.fullmatch(r'<parameter=([a-z_]{1,16})>\n([a-zA-Z0-9_.*-]{1,64})', part)
        if not field:
            return 'format'
        key, value = field.groups()
        if key in values or key not in FIELDS[name][1]:
            return 'fields'
        if FIELDS[name][1][key][0] == 'number':
            if not re.fullmatch('[1-9][0-9]{0,5}', value):
                return 'number'
            value = int(value)
        values[key] = value
    expected = dict(case.args)
    if values.keys() != expected.keys():
        return 'fields'
    return 'pass' if values == expected else 'value'


def render(source):
    from jinja2 import Environment
    from tokenizers import Tokenizer
    tok = Tokenizer.from_str(pinned(source/'tokenizer.json', TOK))
    # Keep default undefined behavior for the publisher's optional arguments.
    env = Environment()
    env.policies['json.dumps_kwargs'] = {'sort_keys': False, 'ensure_ascii': False}
    template = env.from_string(pinned(source/'chat_template.jinja', TEMPLATE))
    def encode(case, effort):
        if effort not in EFFORT:
            raise ValueError('unsupported effort')
        text = template.render(messages=[dict(role='user', content=RULE+'\n'+case.question)],
                               tools=TOOLS, add_generation_prompt=True, reasoning_effort=effort)
        suffix = '<think></think>' if effort == 'off' else '<think>'
        if not text.endswith(suffix) or 'Reasoning effort is set to '+effort+'.' not in text:
            raise ValueError('unexpected effort serialization')
        return tok.encode(text, add_special_tokens=False).ids
    return encode, tok


def split(ids, effort, close_id, tok, case):
    stopped = ids[-1] in STOP
    body = ids[:-1] if stopped else ids
    if effort != 'off':
        if close_id not in body:
            return ('missing_end' if stopped else 'capped_thinking'), len(body), 0
        cut = body.index(close_id) + 1
    else:
        cut = 0
    answer = body[cut:]
    if not stopped:
        return 'capped_answer', cut, len(answer)
    text = tok.decode(answer, skip_special_tokens=False)
    return score(case, text), cut, len(answer)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def predict(opt, ids, case, effort, tok):
    end = tok.encode('</think>', add_special_tokens=False).ids
    if len(end) != 1 or len(ids)+opt.steps > 16384:
        raise ValueError('template or budget')
    env = {k:v for k,v in os.environ.items() if not k.startswith('PUPS_')}
    slots = 2150 if opt.variant in ('t1', 't2', 't3') else 2618
    env.update(PUPS_SLOTS=str(slots), PUPS_SCORES='1')
    if slots == 2150:
        if not opt.bridge:
            raise ValueError('explicit pinned bridge path required')
        env.update(PUPS_BRIDGE=str(opt.bridge), PUPS_PASSES=opt.variant[1])
    if opt.variant in ('real', 'zero'):
        env.update(PUPS_DSH_MODE=opt.variant, PUPS_DSH_DIR=str(opt.binary.resolve().parent))
    if opt.seed is not None:
        env['PUPS_SEED'] = str(opt.seed)
    raw = struct.pack(f'<{len(ids)}I', *ids)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'input.u32'
        path.write_bytes(raw)
        output = subprocess.check_output([opt.binary.resolve(), opt.source, opt.cache,
                                          'mock', path, str(opt.steps)], env=env)
    meta, *rows = map(json.loads, output.splitlines())
    points = [r for r in rows if 'top5' in r]
    fingerprints = [r['scores_sha256'] for r in rows if 'scores_sha256' in r]
    choices = ([r['top5'][0] for r in points] if opt.seed is None else
               [r['sampled_id'] for r in rows if 'sampled_id' in r])
    if (meta['scope'] != 'Strix lab, synthetic telemetry' or meta['slots'] != slots or
            not 1 <= len(choices) <= opt.steps or len(choices) != len(points) or
            len(fingerprints) != len(points) or any(t in STOP for t in choices[:-1]) or
            (len(choices) < opt.steps and choices[-1] not in STOP) or
            any(r['positions'] != len(ids)+i or r['console_qualified'] for i,r in enumerate(points))):
        raise ValueError('invalid native response')
    grade, thinking, answer = split(choices, effort, end[0], tok, case)
    first, last = points[0], points[-1]
    return dict(case=case.key, effort=effort, grade=grade, prompt=len(ids),
                prompt_sha256=digest(raw), output=len(choices), think_including_close=thinking,
                answer=answer, terminated=choices[-1] in STOP, load_ms=meta['load_ms'],
                prompt_ms=first['step_ms'], decode_ms=round(sum(r['step_ms'] for r in points[1:]), 3),
                expert_bytes=last['expert_bytes_total'], prompt_expert_bytes=first['expert_bytes_total'],
                engram_bytes=last['engram_bytes_total'], peak_kib=last['peak_kib'],
                scores_sha256=digest(''.join(fingerprints).encode()))


def run(opt):
    if (platform.node() != 'strix-coordinator' or not 1 <= opt.steps <= 1024 or
            not 1 <= opt.limit <= len(CASES) or sha(opt.binary) != BINARY[opt.variant] or
            sha(opt.cache/'bank/receipt.json') != BANK or sha(opt.cache/'pages/receipt.json') != PAGES):
        raise ValueError('expected Strix, verified lab binary, cache and bounds')
    encode, tok = render(opt.source)
    design = dict(cases=[asdict(c) for c in CASES], tools=TOOLS, rule=RULE)
    plan = [(case, effort) for case in CASES[:opt.limit] for effort in opt.efforts]
    header = dict(scope='Pups v2 Strix lab. Synthetic DSH-shaped tools. No dispatch or live harness.',
                  binary=BINARY[opt.variant], variant=opt.variant, seed=opt.seed, steps=opt.steps,
                  cases=opt.limit, efforts=opt.efforts, console_qualified=False, tokenizer=TOK,
                  template=TEMPLATE, plan_sha256=digest(json.dumps(design, sort_keys=True).encode()))
    with opt.out.open('x') as out:
        print(json.dumps(header), file=out, flush=True)
        for case, effort in plan:
            record = predict(opt, encode(case, effort), case, effort, tok)
            print(json.dumps(record, allow_nan=False), file=out, flush=True)
            print(case.key, effort, record['output'], record['grade'], flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('binary', 'source', 'cache', 'out'):
        parser.add_argument(key, type=Path)
    parser.add_argument('--variant', choices=tuple(BINARY), default='stock')
    parser.add_argument('--efforts', nargs='+', choices=EFFORT, default=list(EFFORT))
    parser.add_argument('--bridge', type=Path)
    parser.add_argument('--seed', type=int)
    parser.add_argument('--steps', type=int, default=512)
    parser.add_argument('--limit', type=int, default=len(CASES))
    run(parser.parse_args())
