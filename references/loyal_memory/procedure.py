# SPDX-License-Identifier: GPL-3.0-only
"""Serial Pups prompt comparison on fixed synthetic Python call migrations.

Treat all model output as untrusted text. The checker only recognizes a
bounded sequence of ASCII identifiers, commas, dots and parentheses.
"""
import argparse
from dataclasses import asdict, dataclass
import hashlib
import inspect
import json
import keyword
from pathlib import Path
import platform
import re
import struct
import time

from references.loyal_calculator import run_model, STOP, TEMPLATE, TOK
from references.loyal_facts import render

BINARY = '95cb0faa68bde7f7fa69838b88e3c3e467d76502ea7977d329421b4ec5b0b596'
BANK = '17ac28790631bdfc0e4b3aa380583d235a30229b55bb4dbf807283fb1c4f9c7b'
PAGES = 'c2b16b127aa847b16e13383798a105e3b4fee8b993081c8bb943a621cae04d2b'
ARMS = ('brief', 'procedure')
BRIEF = (
    "Update the Python call for the new parameter order. Preserve the value passed to each "
    "parameter. All arguments are stable, side-effect-free reads. Keep positional syntax. "
    "Return only the updated call on one line, without Markdown."
)
GUIDE = (
    "Procedure\n"
    "1. Pair each OLD parameter with the actual argument at that position. "
    "Local names may be misleading.\n"
    "2. Read the NEW parameters left to right. Copy each paired argument exactly, "
    "including any field access.\n"
    "3. Check every binding against OLD. Leave a correct call unchanged.\n"
    "Example\n"
    "OLD paint(shade, canvas, opacity)\n"
    "NEW paint(canvas, opacity, shade)\n"
    "CALL paint(palette.red, board, fade)\n"
    "OUTPUT paint(board, fade, palette.red)"
)


@dataclass(frozen=True)
class Case:
    name: str
    old: str
    new: str
    args: str
    expected: str  # Handwritten test oracle. Never passed to prompt construction.

    def call(self, words):
        return f"{self.name}({', '.join(words.split())})"


# Distinct from the worked example. Grouped by arity, two unchanged controls.
CASES = (
    Case('move', 'source target', 'target source', 'left right', 'move(right, left)'),
    Case('label', 'key value', 'value key', 'row.value row.key', 'label(row.key, row.value)'),
    Case('connect', 'host port', 'host port', 'cfg.server cfg.number', 'connect(cfg.server, cfg.number)'),
    Case('copy', 'src dst', 'dst src', 'dst src_path', 'copy(src_path, dst)'),
    Case('post', 'topic data retry', 'retry topic data', 'tag buf n', 'post(n, tag, buf)'),
    Case('write', 'file offset size', 'file size offset', 'fd req.pos req.len',
         'write(fd, req.len, req.pos)'),
    Case('draw', 'x y radius', 'radius y x', 'p.y p.x r', 'draw(r, p.x, p.y)'),
    Case('put', 'bucket key payload', 'key payload bucket', 'dest item.id item.body',
         'put(item.id, item.body, dest)'),
    Case('fetch', 'pool slot count step', 'count pool step slot', 'ctx.pool idx span stride',
         'fetch(span, ctx.pool, stride, idx)'),
    Case('crop', 'left top width height', 'height width top left', 'r.x r.y r.w r.h',
         'crop(r.h, r.w, r.y, r.x)'),
    Case('bind', 'addr family mode flags', 'addr family mode flags', 'ip af style opts.flags',
         'bind(ip, af, style, opts.flags)'),
    Case('route', 'team job rank lane', 'job lane team rank', 'job team lane rank',
         'route(team, rank, job, lane)'),
)


def prompt(case, arm):
    if arm not in ARMS:
        raise ValueError('unknown arm')
    lines = [BRIEF]
    if arm == 'procedure':
        lines.append(GUIDE)
    lines += ['Task', 'OLD '+case.call(case.old), 'NEW '+case.call(case.new),
              'CALL '+case.call(case.args)]
    return '\n'.join(lines)


NAME = r'[a-z][a-z0-9_]{0,30}'
VALUE = NAME + r'(?:\.' + NAME + r')?'
CALL = re.compile(r'(' + NAME + r')[ \t]*\([ \t]*(' + VALUE +
                  r'(?:[ \t]*,[ \t]*' + VALUE + r'){1,3})[ \t]*\)')


def deterministic(case):
    """Use Python's binding rules on inert strings from the trusted input."""
    before, after, values = (s.split() for s in (case.old, case.new, case.args))
    if (not 2 <= len(before) <= 4 or sorted(before) != sorted(after)
            or not re.fullmatch(NAME, case.name) or keyword.iskeyword(case.name)
            or any(not re.fullmatch(NAME, word) for word in before)
            or any(not re.fullmatch(VALUE, v) or any(map(keyword.iskeyword, v.split('.')))
                   for v in values)):
        raise ValueError('requires a pure permutation of the declared simple signature')
    params = [inspect.Parameter(s, inspect.Parameter.POSITIONAL_ONLY) for s in before]
    bound = inspect.Signature(params).bind(*values).arguments
    return case.name+'('+', '.join(bound[name] for name in after)+')'


def grade(case, text, completed):
    """Direct comparison to a literal test key without evaluating, compiling or parsing code."""
    if completed is not True:
        return 'incomplete'
    if not isinstance(text, str) or len(text) > 320 or not text.isascii():
        return 'format'
    clean = text.strip(' \t\r\n')
    match = CALL.fullmatch(clean)
    if not match:
        return 'format'
    if match[1] != case.name:
        return 'callee'
    actual = [v.strip(' \t') for v in match[2].split(',')]
    if sorted(actual) != sorted(case.args.split()):
        return 'arguments'
    normalized = match[1]+'('+', '.join(actual)+')'
    return 'pass' if normalized == case.expected else 'order'


def fingerprint(ids):
    return hashlib.sha256(struct.pack(f'<{len(ids)}I', *ids)).hexdigest()


def design(encode):
    groups = []
    for i, case in enumerate(CASES):
        output = deterministic(case)
        if grade(case, output, True) != 'pass':
            raise ValueError('trusted transformation and written key disagree')
        for arm in (ARMS if i%2 == 0 else ARMS[::-1]):
            text = prompt(case, arm)
            ids = encode(text)
            if not 1 <= len(ids) <= 320:
                raise ValueError('unexpected prompt size')
            groups.append(dict(name=case.name, arm=arm, prompt=text, tokens=len(ids),
                               sha256=fingerprint(ids)))
    return dict(cases=list(map(asdict, CASES)), runs=groups)


def summary(rows):
    by_key = {(r['name'], r['arm']):r for r in rows}
    keys = {(c.name, a) for c in CASES for a in ARMS}
    if set(by_key) != keys or len(rows) != len(keys):
        raise ValueError('incomplete paired comparison')
    paired = dict(both=[], brief_only=[], procedure_only=[], neither=[])
    total = {}
    for case in CASES:
        wins = [a for a in ARMS if by_key[case.name,a]['grade'] == 'pass']
        key = ('both' if len(wins)==2 else wins[0]+'_only' if wins else 'neither')
        paired[key].append(case.name)
    for arm in ARMS:
        group = [by_key[c.name, arm] for c in CASES]
        passed = [c for c,r in zip(CASES, group, strict=True) if r['grade']=='pass']
        total[arm] = dict(passed=len(passed), unchanged_passed=sum(c.old == c.new for c in passed),
                          emitted_ids=sum(len(r['run']['ids']) for r in group),
                          **{k:sum(r['run'][k] for r in group)
                             for k in ('prompt','expert_bytes','engram_bytes',
                                       'load_ms','prompt_ms','decode_ms')})
    return dict(pairs=paired, totals=total)


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def run(args):
    import tokenizers
    import jinja2
    from engines.loyal.prepare import verify, REVISION
    if (platform.node() != 'strix-coordinator' or args.binary.name != 'test-pups'
            or sha(args.binary) != BINARY or sha(args.cache/'bank/receipt.json') != BANK
            or sha(args.cache/'pages/receipt.json') != PAGES or args.out.exists()
            or verify(args.source) != 149):
        raise ValueError('requires verified Strix lab assets and a new output directory')
    encode, tok = render(args.source)
    plan = design(encode)
    start = time.perf_counter_ns()
    reference = [deterministic(case) for case in CASES]
    elapsed = time.perf_counter_ns()-start
    plan.update(binary=BINARY, tokenizer=TOK, template=TEMPLATE, bank=BANK, pages=PAGES,
                tokenizers=tokenizers.__version__, jinja2=jinja2.__version__, revision=REVISION,
                harness=sha(Path(__file__)), console_qualified=False, steps=64,
                scope='Strix lab greedy full call, no tools or thinking, one fresh process per arm.')
    args.out.mkdir()
    path = args.out/'design.json'
    with path.open('x') as out:
        print(json.dumps(plan, indent=2), file=out)
    frozen = sha(path)
    print('frozen plan', frozen, flush=True)
    by_name = {c.name:c for c in CASES}
    rows = []
    with (args.out/'calls.jsonl').open('x') as out:
        for i, spec in enumerate(plan['runs']):
            case = by_name[spec['name']]
            record = run_model(args, encode(spec['prompt']), None, hashes=True)
            ids = record['ids']
            if (record['prompt_sha256'] != spec['sha256'] or record['prompt'] != spec['tokens']
                    or any(v in STOP for v in ids[:-1]) or
                    record['completed'] != (ids[-1] in STOP) or
                    (not record['completed'] and len(ids)!=64)):
                raise ValueError('unexpected trial transcript')
            text = tok.decode(ids[:-1] if record['completed'] else ids, skip_special_tokens=False)
            row = dict(name=case.name, arm=spec['arm'], run=record, text=text,
                       grade=grade(case, text, record['completed']))
            print(json.dumps(row, allow_nan=False), file=out, flush=True)
            print(i+1, len(plan['runs']), case.name, spec['arm'], flush=True)
            rows.append(row)
    if sha(path) != frozen or sha(args.binary) != BINARY:
        raise ValueError('changed trial artifacts')
    results = summary(rows)
    results.update(plan_sha256=frozen, rows_sha256=sha(args.out/'calls.jsonl'),
                   deterministic=dict(outputs=reference, elapsed_ns=elapsed,
                                      passed=sum(grade(c,y,True)=='pass'
                                                 for c,y in zip(CASES, reference, strict=True))),
                   console_qualified=False)
    with (args.out/'summary.json').open('x') as out:
        print(json.dumps(results, indent=2, allow_nan=False), file=out)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('binary','source','cache','out'):
        parser.add_argument(key, type=Path)
    run(parser.parse_args())
