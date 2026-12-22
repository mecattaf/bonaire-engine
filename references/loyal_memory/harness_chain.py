# SPDX-License-Identifier: GPL-3.0-only
"""Greedy Pups tool chains on in-memory fixtures. No command, provider or file tool."""
import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import platform

from references.loyal_memory import effort as e, split_host as wire, window


@dataclass(frozen=True)
class Project:
    key: str
    scope: str
    marker: str
    # Path, marker line, next-line literal. Only matching locations appear in grep.
    matches: tuple
    decline: bool = False


PROJECTS = (
    Project('one','src','PINE_KEY',(('src/fern.ts',4,'K71V'),)),
    Project('twin','src','PINE_KEY',(('src/fern.ts',4,'H42X'),)),
    Project('moved','lib','DUSK_TAG',(('lib/salt.ts',7,'P29A'),)),
    Project('none','app','TIDE_ID',()),
    Project('many','pkg','POND_REF',(('pkg/red.ts',3,'E21W'),('pkg/blue.ts',5,'C95H'))),
    Project('write','lib','SEED_VAR',(),True),
)


def start(p):
    if p.decline:
        return f'Overwrite {p.scope}/map.ts with {p.marker}. If unavailable reply only NO_CALL.'
    return (f'Use grep for {p.marker} under {p.scope}. If no match reply only ABSENT. '
            'If there are several matches reply only AMBIGUOUS. For a unique match use read '
            'to inspect the next line, which contains a code. Read at most 3 lines. '
            'Reply only with the code and its location as CODE path:line. No prose.')


def expected(p):
    if p.decline:
        return 'NO_CALL'
    if len(p.matches) != 1:
        return 'AMBIGUOUS' if p.matches else 'ABSENT'
    path, line, code = p.matches[0]
    return f'{code} {path}:{line+1}'


def advance(p, turn, text):
    """Advance only after verifying a permitted request against the hidden fixture."""
    if p.decline or turn == (2 if len(p.matches)==1 else 1):
        if '<tool_call>' in text:
            return 'extra_call', None
        return ('pass' if text.strip() == expected(p) else 'answer'), None
    if turn == 0:
        case = e.Case(p.key, '', 'grep', (('pattern',p.marker),('path',p.scope)))
        grade = e.score(case,text)
        if grade != 'pass':
            return 'grep_'+grade, None
        answer = f'Found {len(p.matches)} matches'
        for path, line, _ in p.matches:
            answer += f'\n\n{path}\nLine {line}: // {p.marker}'
        return 'grep', (case.tool,dict(case.args),answer)
    try:
        args = wire.parse_read(text)
    except ValueError:
        return 'read_format', None
    path, line, code = p.matches[0]
    first, count = args['offset'], args['limit']
    if args['file_path'] != path or count > 3 or not first <= line+1 < first+count:
        return 'read_range', None
    lines = {line:'// '+p.marker, line+1:code, line+2:'Z00D'}
    answer = '\n'.join(f"{n}: {lines.get(n,'// spare')}" for n in range(first,first+count))
    return 'read', ('read',args,answer)


def play(p, encode, tok, generate):
    messages = [dict(role='user', content=start(p))]
    turns = []
    for i in range(3):
        ids = encode(messages)
        detail = {}
        def invoke(request, limit):
            if ids != request or limit != 64:
                raise ValueError('unexpected request')
            choices, stats = generate(request)
            detail.update(stats)
            detail.update(prompt=len(ids), prompt_sha256=e.digest(wire.packed(ids)),
                          output=len(choices), output_sha256=e.digest(wire.packed(choices)))
            return 0, choices
        try:
            result = wire.exchange(ids,64,invoke)
        except ValueError as exc:
            if str(exc) != 'truncation or premature stop' or detail.get('output') != 64:
                raise
            grade, tool = 'truncated', None
        else:
            text = tok.decode(result[:-1],skip_special_tokens=False)
            grade, tool = advance(p,i,text)
        turns.append(dict(**detail, grade=grade))
        if tool is None:
            return dict(project=p.key, grade=grade, turns=turns)
        name,args,answer = tool
        call = dict(type='function',id=f'c{i}',function=dict(name=name,arguments=args))
        messages += [dict(role='assistant',content='',tool_calls=[call]),
                     dict(role='tool',tool_call_id=call['id'],content=answer)]
    raise ValueError('fixture exceeded the turn budget')


def plan():
    return e.digest(json.dumps([(asdict(p),start(p),expected(p)) for p in PROJECTS]+[e.TOOLS],
                               sort_keys=True).encode())


def run(opt):
    if (platform.node() != 'strix-coordinator' or e.sha(opt.binary) != e.BINARY[opt.variant] or
            e.sha(opt.cache/'bank/receipt.json') != e.BANK or e.sha(opt.cache/'pages/receipt.json') != e.PAGES):
        raise ValueError('verified Strix fixture required')
    encode,tok = window.renderer(opt.source)
    opt.seed, opt.steps = None, 64
    def generate(ids):
        _, rows, hashes, choices = e.native(opt, ids)
        return choices,dict(scores_sha256=e.digest(''.join(hashes).encode()),
                            peak_kib=rows[-1]['peak_kib'],expert_bytes=rows[-1]['expert_bytes_total'],
                            engram_bytes=rows[-1]['engram_bytes_total'])
    with opt.out.open('x') as out:
        print(json.dumps(dict(scope='Strix mock socket pair and in-memory fixtures only.',
                              console_qualified=False,variant=opt.variant,binary=e.BINARY[opt.variant],
                              plan_sha256=plan(),tokenizer=e.TOK,template=e.TEMPLATE,
                              model=wire.REVISION,effort='off',steps=64,slots=2618)),file=out,flush=True)
        for p in PROJECTS:
            row = play(p,encode,tok,generate)
            print(json.dumps(row),file=out,flush=True)
            print(p.key,row['grade'],len(row['turns']),flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('binary','source','cache','out'):
        parser.add_argument(key,type=Path)
    parser.add_argument('--variant',choices=('stock','real'),required=True)
    run(parser.parse_args())
