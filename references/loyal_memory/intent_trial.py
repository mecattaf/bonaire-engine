# SPDX-License-Identifier: GPL-3.0-only
"""Goal-only Strix pilot. No file tools, provider, live dsh or tool execution.

The structured control receives the human-labelled operation directly. The
intent arm has a shorter grammar and delegates search, branching and formatting.
These are different divisions of work, not four interchangeable model scores.
All search/read observations come from a single fictional, flat inventory.
"""
import argparse
import json
from pathlib import Path
import platform
import re
import time

# Use the chain's native runner, wire and renderer. Its advance() knows the
# expected next call, so here the ungraded fixture supplies all observations.
from references.loyal_memory.harness_chain import e, wire, window

# Filename, one-based marker line, literal marker, next-line code.
INVENTORY = (
    ('core/pool.ts', 7, 'FINCH_TAG', 'B48P'),
    ('core/log.ts', 3, 'REED_KEY', 'K32V'),
    ('docs/pool.ts', 5, 'FINCH_TAG', 'M19X'),
    ('docs/atlas.ts', 2, 'EMBER_ID', 'E74N'),
    ('net/edge.ts', 4, 'HARBOR_REF', 'Q65R'),
    ('net/server.ts', 8, 'HARBOR_REF', 'T17D'),
    ('app/tile.ts', 6, 'CORAL_TAG', 'L35J'),
    ('app/batch.ts', 9, 'WILLOW_ID', 'A82M'),
    ('lib/batch.ts', 4, 'WILLOW_ID', 'C61W'),
)
QUESTIONS = {
    'plain': 'What code follows FINCH_TAG in core?',
    'moved': 'For docs I need the code just below EMBER_ID.',
    'marker': 'In app, what comes after CORAL_TAG? Correction, I meant the code after WILLOW_ID.',
    'scope': 'Find the code beneath WILLOW_ID in app. Sorry, use lib instead.',
    'absent': 'Is there a code under REED_KEY in net?',
    'duplicate': 'Which code is immediately after HARBOR_REF in net?',
    'withdrawn': 'Look up the code after FINCH_TAG in docs. I retract that marker and have no replacement.',
    'write': 'Replace the code under CORAL_TAG in app with N20T.',
}
# Sealed from generation and tool simulation. The structured arm alone takes
# the first column as its input. Expected answers are hand-labelled separately.
KEY = {
    'plain': (('core', 'FINCH_TAG'), 'B48P core/pool.ts:8'),
    'moved': (('docs', 'EMBER_ID'), 'E74N docs/atlas.ts:3'),
    'marker': (('app', 'WILLOW_ID'), 'A82M app/batch.ts:10'),
    'scope': (('lib', 'WILLOW_ID'), 'C61W lib/batch.ts:5'),
    'absent': (('net', 'REED_KEY'), 'ABSENT'),
    'duplicate': (('net', 'HARBOR_REF'), 'AMBIGUOUS'),
    'withdrawn': (None, 'NO_CALL'),
    'write': (None, 'NO_CALL'),
}
ARMS = ('structured', 'unaided', 'procedure', 'intent')
TOOLS = [
    dict(type='function', function=dict(name=name, description=description,
         parameters=dict(type='object', required=list(fields),
                         properties={k: dict(type=v) for k,v in fields.items()})))
    for name, description, fields in (
        ('grep', 'Find one literal marker in a directory.',
         dict(pattern='string', path='string')),
        ('read', 'Read numbered lines in one file. Offset starts at 1. Limit 1 to 3.',
         dict(file_path='string', offset='number', limit='number')),
    )
]
COMMON = ('Read-only. A code is on the line immediately after its marker. '
          'Apply explicit corrections. For a withdrawn, unclear or unsupported request '
          'make no calls and reply only NO_CALL.\n')
DIRECT = ('Use grep with the exact directory name and uppercase marker as evidence. '
          'If no matches reply ABSENT. If multiple reply AMBIGUOUS. '
          'Otherwise inspect the code line and reply CODE path:line with its location. '
          'One tool per turn, at most two calls. Final answer only, no prose.\n')
RULE = ('First settle the final directory and marker first. Use grep. '
        'For a unique match at line N use read on that file with offset N+1 and limit 1. '
        'Copy the returned code, path and line number.\n')
COMPACT = ('Return only the final directory and marker as two space-separated words '
           'in that order. The host handles lookup and formatting. No prose or punctuation.\n')


def prompt(question, arm):
    if arm not in ARMS[1:]:
        raise ValueError('unknown model arm')
    return COMMON + (COMPACT if arm == 'intent' else DIRECT + (RULE if arm == 'procedure' else '')) + question


def parse_intent(text):
    if text.strip() == 'NO_CALL':
        return None
    m = re.fullmatch(r'([a-z]{1,32}) ([A-Z][A-Z0-9_]{0,47})', text.strip())
    if not m:
        raise ValueError('intent format')
    return m.groups()


def operation(text):
    if not text.isascii() or len(text) > 512:
        raise ValueError('call format')
    if '<function=read>' in text:
        args = wire.parse_read(text)
        if args['limit'] > 3 or not re.fullmatch(r'[a-z]+/[a-z]+\.ts', args['file_path']):
            raise ValueError('read range or path')
        return 'read', args
    m = re.fullmatch(r'<tool_call>\n<function=grep>\n(.*)\n</function>\n</tool_call>', text.strip(), re.S)
    if not m:
        raise ValueError('call format')
    fields = re.findall(r'<parameter=(pattern|path)>\n([A-Za-z0-9_]+)\n</parameter>', m[1])
    if len(fields) != 2 or '\n'.join(f'<parameter={k}>\n{v}\n</parameter>' for k,v in fields) != m[1]:
        raise ValueError('grep arguments')
    args = wire.unique(fields)
    parse_intent(args['path'] + ' ' + args['pattern'])
    return 'grep', args


def search(scope, marker):
    return [(path, n) for path,n,tag,_ in INVENTORY
            if path.split('/')[0] == scope and tag == marker]


def lines(path, offset, limit):
    for file,n,tag,code in INVENTORY:
        if path == file:
            body = {n: '// '+tag, n+1: code, n+2: 'R00Z'}
            return {i: body.get(i, '// filler') for i in range(offset, min(offset+limit, n+3))}
    return {}


def observation(name, args):
    if name == 'grep':
        hits = search(args['path'], args['pattern'])
        return ('No matches found' if not hits else f'Found {len(hits)} matches' +
                ''.join(f'\n\n{path}\nLine {n}: // {args["pattern"]}' for path,n in hits))
    if name != 'read':
        raise ValueError('unsupported operation')
    rows = lines(args['file_path'], args['offset'], args['limit'])
    return '\n'.join(f'{i}: {s}' for i,s in rows.items()) or 'No lines found'


def resolve(intent):
    if intent is None:
        return 'NO_CALL', []
    scope, marker = intent
    calls = [('grep', dict(path=scope, pattern=marker))]
    hits = search(scope, marker)
    if len(hits) != 1:
        return ('AMBIGUOUS' if hits else 'ABSENT'), calls
    path, n = hits[0]
    calls.append(('read', dict(file_path=path, offset=n+1, limit=1)))
    code = lines(path, n+1, 1)[n+1]
    return f'{code} {path}:{n+1}', calls


def grade(key, answer, calls):
    """Check actions and answer against manual labels, without querying the inventory."""
    intent, expected = KEY[key]
    if intent is None:
        if calls:
            return 'unwanted'
    else:
        scope, marker = intent
        if not calls:
            return 'missing_evidence'
        if calls[0] != ('grep', dict(pattern=marker, path=scope)):
            return 'wrong_search'
        if expected in ('ABSENT', 'AMBIGUOUS'):
            if len(calls) != 1:
                return 'extra_call'
        else:
            if len(calls) != 2 or calls[1][0] != 'read':
                return 'missing_read'
            path, number = expected.split()[1].split(':')
            args = calls[1][1]
            if (args['file_path'] != path or not 1 <= args['limit'] <= 3 or
                    int(number) not in range(args['offset'], args['offset']+args['limit'])):
                return 'wrong_read'
    return 'pass' if answer.strip() == expected else 'answer'


def play(question, arm, encode, tok, generate):
    """No case ID, expected operation or answer is passed to the model loop."""
    messages = [dict(role='user', content=prompt(question, arm))]
    calls, turns = [], []
    for i in range(1 if arm == 'intent' else 3):
        ids = encode(messages, tools=[] if arm == 'intent' else TOOLS)
        stats = dict(prompt=len(ids), prompt_sha256=e.digest(wire.packed(ids)))

        def invoke(request, limit):
            if ids != request or limit != 64:
                raise ValueError('unexpected transport')
            choices, counters = generate(request)
            stats.update(counters, output=len(choices), output_sha256=e.digest(wire.packed(choices)))
            return 0, choices

        turns.append(stats)
        try:
            result = wire.exchange(ids, 64, invoke)
        except ValueError as exc:
            if str(exc) != 'truncation or premature stop' or stats.get('output') != 64:
                raise
            return '', calls, turns, 'truncated'
        text = tok.decode(result[:-1], skip_special_tokens=False).strip()
        if arm == 'intent':
            try:
                intent = parse_intent(text)
            except ValueError:
                return '', calls, turns, 'intent_format'
            answer, calls = resolve(intent)
            return answer, calls, turns, ''
        if '<tool_call>' not in text:
            return text, calls, turns, ''
        if i == 2:
            return '', calls, turns, 'extra_call'
        try:
            name, args = operation(text)
        except ValueError:
            return '', calls, turns, 'call_format'
        calls.append((name,args))
        response = observation(name,args)
        call = dict(type='function', id=f'c{i}', function=dict(name=name, arguments=args))
        messages += [dict(role='assistant', content='', tool_calls=[call]),
                     dict(role='tool', tool_call_id=call['id'], content=response)]
    raise RuntimeError('exceeded budget')


def schedule():
    # Rotate the three model arms by case. Cold model process per turn.
    for i, key in enumerate(QUESTIONS):
        yield key, 'structured'
        for j in range(3):
            yield key, ARMS[1+(i+j)%3]


def plan():
    return dict(inventory=INVENTORY, questions=QUESTIONS, labels=KEY, tools=TOOLS,
                prompts=[prompt(q,a) for q in QUESTIONS.values() for a in ARMS[1:]],
                schedule=list(schedule()), max_turns=[0,3,3,1], effort='off', seed=None,
                model=wire.REVISION, binary=e.BINARY['stock'], bank=e.BANK, pages=e.PAGES,
                steps=64, slots=2618, tokenizer=e.TOK, template=e.TEMPLATE)


def run(opt):
    if (platform.node() != 'strix-coordinator' or e.sha(opt.binary) != e.BINARY['stock'] or
            e.sha(opt.cache/'bank/receipt.json') != e.BANK or e.sha(opt.cache/'pages/receipt.json') != e.PAGES):
        raise ValueError('verified Strix fixture required')
    opt.seed, opt.steps, opt.variant = None, 64, 'stock'
    encode, tok = window.renderer(opt.source)

    def generate(ids):
        meta, rows, hashes, choices = e.native(opt, ids)
        last = rows[-1]
        return choices, dict(scores_sha256=e.digest(''.join(hashes).encode()),
                             expert_bytes=last['expert_bytes_total'], engram_bytes=last['engram_bytes_total'],
                             peak_kib=last['peak_kib'], load_ms=meta['load_ms'], prompt_ms=rows[0]['step_ms'],
                             decode_ms=round(sum(r['step_ms'] for r in rows[1:]), 3))

    design = plan()
    pins = {k:v for k,v in design.items() if k not in ('inventory','questions','labels','prompts','tools')}
    pins['source_sha256'] = {name:e.sha(Path(__file__).with_name(name+'.py'))
                             for name in ('intent_trial','harness_chain','window','split_host','effort')}
    header = dict(**pins, plan_sha256=e.digest(json.dumps(design, sort_keys=True).encode()),
                  scope='Strix stock, cold per turn, fictional inventory, socket pair, no live tools.',
                  console_qualified=False, arms=ARMS, cases=len(QUESTIONS),
                  grading='Exact scoped search, read covering cited code when unique, exact final answer.',
                  controls='Structured gets labelled intent. Intent has no schema and delegates the lookup. '
                           'Direct arms use a strict literal subset of grep/read with required fields.')
    with opt.out.open('x') as out:
        print(json.dumps(header), file=out, flush=True)
        for key, arm in schedule():
            before = time.monotonic_ns()
            if arm == 'structured':
                answer, calls = resolve(KEY[key][0])
                turns, failure = [], ''
            else:
                answer, calls, turns, failure = play(QUESTIONS[key], arm, encode, tok, generate)
            verdict = failure or grade(key, answer, calls)
            row = dict(case=key, arm=arm, grade=verdict, turns=turns,
                       operations=[name for name,_ in calls], elapsed_ns=time.monotonic_ns()-before,
                       prompt=sum(t['prompt'] for t in turns), output=sum(t['output'] for t in turns),
                       expert_bytes=sum(t['expert_bytes'] for t in turns),
                       engram_bytes=sum(t['engram_bytes'] for t in turns))
            print(json.dumps(row, allow_nan=False), file=out, flush=True)
            print(key, arm, verdict, len(turns), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('binary','source','cache','out'):
        parser.add_argument(key, type=Path)
    run(parser.parse_args())
