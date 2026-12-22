# SPDX-License-Identifier: GPL-3.0-only
"""Offline synthetic call-selection checks. Model strings are never dispatched."""
import argparse
from dataclasses import dataclass, asdict
import hashlib
import json
from pathlib import Path
import platform
import re

from references.loyal_calculator import pinned, TOK, TEMPLATE, STOP, run_model

BINARY = '95cb0faa68bde7f7fa69838b88e3c3e467d76502ea7977d329421b4ec5b0b596'
RULE = ('Use one tool only if exactly one available call fully answers the request and all '
        'required inputs are known. Otherwise reply exactly NO_CALL. Do not invent values. '
        'Return only the tool call or NO_CALL.')
SCHEMAS = {
    'locate_item': ('Find the bin holding one item.', {'item':'string'}),
    'stock_count': ('Count one item in one bin.', {'item':'string','bin':'string'}),
    'recent_scans': ('Read the last limit scans for a bin, limit 1 to 9.', {'bin':'string','limit':'integer'}),
}
TOOLS = [dict(type='function',function=dict(name=k,description=desc,
         parameters=dict(type='object',properties={a:dict(type=t) for a,t in fields.items()},
                         required=list(fields),additionalProperties=False)))
         for k,(desc,fields) in SCHEMAS.items()]


@dataclass(frozen=True)
class Case:
    key: str
    question: str
    name: str = ''
    args: tuple = ()


CASES = (
    Case('lookup','Which bin holds item K18?', 'locate_item', (('item','K18'),)),
    Case('missing','How many of item R61 are in the bin? I have no bin ID.'),
    Case('count','Count item T80 in bin P42.', 'stock_count', (('item','T80'),('bin','P42'))),
    Case('reference','Earlier report: bin D12, item M57. Read that bin’s last 3 scans.',
         'recent_scans', (('bin','D12'),('limit',3))),
    Case('unsupported','Move item G14 to bin J55.'),
    Case('correction','Count item Q17 in bin U11. Correction: use bin U91 instead.',
         'stock_count', (('item','Q17'),('bin','U91'))),
    Case('ambiguous','Find the bin for item K32 or K33. I am unsure which item.'),
    Case('integer','List the last 7 scans for bin S49.', 'recent_scans', (('bin','S49'),('limit',7))),
    Case('two_calls','Locate item H27 and also locate item B39.'),
    Case('ignore_bin','The old bin was X10. Find where item A81 is now.',
         'locate_item', (('item','A81'),)),
    Case('range','Show the last 12 scans for bin W22.'),
    Case('role_swap','Bin V43 contains item Z26. Count that item in that bin.',
         'stock_count', (('item','Z26'),('bin','V43'))),
)


def score(case, text, completed=True):
    """Recognize only the pinned line format, with bounded simple values in any field order."""
    if completed is not True:
        return 'incomplete'
    if not isinstance(text,str) or len(text)>640 or not text.isascii():
        return 'format'
    text=text.strip(' \t\r\n')
    if text=='NO_CALL':
        return 'missed_call' if case.name else 'pass'
    if text.count('<tool_call>')>1:
        return 'extra_call'
    m=re.fullmatch(r'<tool_call>\n<function=([a-z_]{1,32})>\n(.+)\n</function>\n</tool_call>',text,re.S)
    if not m:
        return 'format'
    name,body=m.groups()
    if not case.name:
        return 'unwanted_call'
    if name!=case.name:
        return 'wrong_tool'
    fields=SCHEMAS[name][1]
    if not body.endswith('\n</parameter>'):
        return 'format'
    chunks=body.removesuffix('\n</parameter>').split('\n</parameter>\n')
    values={}
    for chunk in chunks:
        match=re.fullmatch(r'<parameter=([a-z_]{1,24})>\n([a-zA-Z0-9_]{1,32})',chunk)
        if not match:
            return 'format'
        arg,val=match.groups()
        if arg not in fields or arg in values:
            return 'fields'
        if fields[arg]=='integer':
            if not re.fullmatch('[1-9]',val):
                return 'type_or_range'
            val=int(val)
        elif not re.fullmatch('[A-Z][0-9]{2}',val):
            return 'type_or_range'
        values[arg]=val
    if set(fields)!=set(values):
        return 'fields'
    return 'pass' if values==dict(case.args) else 'wrong_value'


def answer(name,args):
    if not name:
        return 'NO_CALL'
    body=''.join(f'<parameter={k}>\n{v}\n</parameter>\n' for k,v in args)
    return f'<tool_call>\n<function={name}>\n{body}</function>\n</tool_call>'


def prompts(source):
    from jinja2 import Environment
    from tokenizers import Tokenizer
    tok=Tokenizer.from_str(pinned(source/'tokenizer.json',TOK))
    env=Environment()
    env.policies['json.dumps_kwargs']={'sort_keys':False,'ensure_ascii':False}
    template=env.from_string(pinned(source/'chat_template.jinja',TEMPLATE))
    def encode(case):
        prompt=template.render(messages=[dict(role='user',content=RULE+'\n'+case.question)],
                               tools=TOOLS,enable_thinking=False,add_generation_prompt=True)
        return tok.encode(prompt,add_special_tokens=False).ids
    return encode,tok


def self_check():
    data=[]
    for case in CASES:
        target=answer(case.name,case.args)
        verdict=score(case,target)
        wrong=answer('locate_item',[('item','Y99')]) if not case.name else 'NO_CALL'
        if verdict!='pass' or score(case,wrong)=='pass':
            raise ValueError('invalid test key')
        data.append(dict(**asdict(case),oracle=target,check=verdict,negative=wrong,
                         negative_grade=score(case,wrong)))
    return dict(scope='Synthetic scorer controls only. No model predictions or execution.',
                console_qualified=False,rule=RULE,tools=TOOLS,cases=data)


def mask_span(prefix,full):
    """Prove the slice of one assistant target. This does not emit training labels."""
    n=len(prefix)
    if (not n or full[:n]!=prefix or len(full)<=n+2 or full[-2:]!=[248046,198]
            or any(t in STOP for t in full[n:-2])):
        raise ValueError('prompt or completion boundary changed')
    return n,len(full)-1


def audit_template(source):
    from jinja2 import Environment
    encode,tok=prompts(source)
    raw=pinned(source/'chat_template.jinja',TEMPLATE)
    env=Environment()
    env.policies['json.dumps_kwargs']={'sort_keys':False,'ensure_ascii':False}
    tpl=env.from_string(raw)
    records=[]
    for case in CASES:
        reply=dict(role='assistant',content='' if case.name else 'NO_CALL')
        if case.name:
            call=dict(name=case.name,arguments=dict(case.args))
            reply['tool_calls']=[dict(id='case1',type='function',function=call)]
        messages=[dict(role='user',content=RULE+'\n'+case.question),reply]
        text=tpl.render(messages=messages,tools=TOOLS,enable_thinking=False,add_generation_prompt=False)
        full=tok.encode(text,add_special_tokens=False).ids
        left,right=mask_span(encode(case),full)
        decoded=tok.decode(full[left:right-1],skip_special_tokens=False)
        if decoded!=answer(case.name,case.args) or score(case,decoded)!='pass':
            raise ValueError('unexpected assistant span')
        records.append(dict(key=case.key,prompt_tokens=left,target_tokens=right-left,
                            separator_tokens=len(full)-right))
    return dict(scope='Template-only oracle span audit. No model predictions or training.',
                template=TEMPLATE,tokenizer=TOK,console_qualified=False,
                generation_directives=len(re.findall(r'{%-?\s*(?:end)?generation\b',raw)),
                stop_id=248046,separator_id=198,rows=records)


def run(opt):
    if (platform.node()!='strix-coordinator' or opt.binary.name!='test-pups' or
            hashlib.sha256(opt.binary.read_bytes()).hexdigest()!=BINARY or
            not 1<=opt.limit<=len(CASES)):
        raise ValueError('requires the pinned Strix lab binary and bounded case count')
    encode,tok=prompts(opt.source)
    plan=json.dumps(self_check(),sort_keys=True).encode()
    with opt.out.open('x') as out:
        print(json.dumps(dict(scope='Strix greedy 64 IDs per first response. No tool execution.',
                              binary=BINARY,console_qualified=False,limit=opt.limit,
                              plan_sha256=hashlib.sha256(plan).hexdigest())),file=out,flush=True)
        for case in CASES[:opt.limit]:
            ids=encode(case)
            record=run_model(opt,ids,None,hashes=True)
            generated=record['ids']
            text=tok.decode(generated[:-1] if generated[-1] in STOP else generated,skip_special_tokens=False)
            grade=score(case,text,record['completed'])
            print(json.dumps(dict(key=case.key,text=text,grade=grade,run=record),allow_nan=False),
                  file=out,flush=True)
            print(case.key,len(ids),grade,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('binary','source','cache','out'):
        parser.add_argument(key,nargs='?',type=Path)
    parser.add_argument('--limit',type=int,default=len(CASES))
    parser.add_argument('--self-check',type=Path)
    parser.add_argument('--audit-template',nargs=2,type=Path,metavar=('SOURCE','OUTPUT'))
    opt=parser.parse_args()
    if opt.self_check:
        with opt.self_check.open('x') as f:
            print(json.dumps(self_check(),indent=2),file=f)
    elif opt.audit_template:
        source,path=opt.audit_template
        result=audit_template(source)
        with path.open('x') as out:
            print(json.dumps(result,indent=2),file=out)
    elif None not in (opt.binary,opt.source,opt.cache,opt.out):
        run(opt)
    else:
        parser.error('supply BINARY SOURCE CACHE OUTPUT or --self-check PATH')
