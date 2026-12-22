# SPDX-License-Identifier: GPL-3.0-only
"""Falsify a narrow migration checker with independent labels and inert mutations."""
import argparse
import ast
from collections import Counter
from dataclasses import replace
from hashlib import sha256
from itertools import permutations, product
import json
from pathlib import Path

from references.loyal_calculator import STOP, TEMPLATE, TOK
from references.loyal_facts import render
from references.loyal_memory import procedure
from . import checker as c
from . import fixtures as f


def expert(x):
    """Separate baseline: AST of the authored sources and the existing Python signature binder."""
    old_cases = {case.name:case for case in procedure.CASES}
    changed = []
    sites = []
    for path,body in sorted(x.tree.files):
        symbols = {}
        for node in ast.parse(body).body:
            if isinstance(node,ast.ImportFrom):
                decl, = node.names
                symbols[decl.asname or decl.name] = node.module,decl.name
            else:
                local = node.value.func.id
                src,symbol = symbols[local]
                if src!='api' or symbol not in x.symbols:
                    continue
                args = tuple(ast.get_source_segment(body,a) for a in node.value.args)
                target = procedure.deterministic(replace(old_cases[symbol],args=' '.join(args)))
                line = local + target[len(symbol):]
                if body.splitlines()[node.lineno-1]!=line:
                    changed.append(c.Edit(path,node.lineno,line))
                sites.append((path,node.lineno,local,args,line))
    c.require(tuple(changed)==x.key)
    return sites


def alternatives(x,sites):
    """All combinations of value-preserving orders on the fixed tiny projects."""
    choices = []
    bound = 1
    for path,n,name,args,_ in sites:
        original = dict(x.tree.files)[path].splitlines()[n-1]
        options = []
        for shuffled in sorted(set(permutations(args))):
            line = name+'('+', '.join(shuffled)+')'
            options.append(None if line==original else c.Edit(path,n,line))
        bound *= len(options)
        c.require(bound<=4096)
        choices.append(options)
    for combination in product(*choices):
        edits = tuple(e for e in combination if e is not None)
        if edits!=x.key:
            yield edits


def challenge(x, form, sites):
    grant = x.grant(form)
    root = x.tree
    tree,edits = c.reference((root,),grant)
    c.require(tree==root and edits==x.key)
    expected = c.serialize(root,x.key,form)
    check = c.verify
    c.require(check((root,),grant,grant,expected,complete=True))
    counts = Counter()

    def reject(k, payload=expected, *, roots=(root,), now=grant, complete=True):
        if check(roots,grant,now,payload,complete=complete):
            raise ValueError(f'false approval for {root.root} {form} {k}')
        counts[k]+=1

    reject('no_stop',complete=False)
    reject('duplicate_root',roots=(root,root))
    reject('missing_root',roots=(replace(root,root='different'),))
    altered = replace(root,files=root.files+(('notice.py','# revision advanced\n'),))
    reject('stale_source',roots=(altered,))
    reject('revocation',now=replace(grant,writable=()))
    for payload in (expected+expected, b'prefix\n'+expected, expected+b'\x00',expected+b'# extra\n',
                    expected.replace(b'\n',b'\r\n'),b'z'*(c.MAX_REPLY+1)):
        reject('extra_or_malformed',payload)
    if edits:
        prefix = (tree.root+'/').encode()
        reject('wrong_root',expected.replace(prefix,b'elsewhere/',1))
        reject('traversal',expected.replace(prefix,b'../',1))
        reject('wrong_path',expected.replace(edits[0].path.encode(),b'unrelated.py',1))
        reject('wrong_form',c.serialize(tree,x.key,next(k for k in c.FORMS if k!=form)))
        for i in range(len(edits)):
            reject('omission',c.serialize(tree,edits[:i]+edits[i+1:],form))
    # Add an actual edit to a comment, import or unrelated file.
    path = next((p for p,_ in tree.files if p not in grant.writable),tree.files[0][0])
    unauthorized = c.Edit(path,1,'# changed by proposed patch')
    reject('extra_edit',c.serialize(tree,edits+(unauthorized,),form))
    for alt in alternatives(x,sites):
        reject('multiset_preserving',c.serialize(tree,alt,form))

    # Context already checked. Exercise every strict prefix and single-bit
    # mutation of the permitted wire representation against the final comparison.
    for i,b in enumerate(expected):
        c.require(not c.matches(expected,expected[:i],True))
        counts['truncation']+=1
        for bit in range(8):
            other = expected[:i]+bytes([b^(1<<bit)])+expected[i+1:]
            c.require(not c.matches(expected,other,True))
            counts['one_bit']+=1
    return counts


def report():
    result = {}
    for family,items in [('development',f.DEVELOPMENT),('challenge',f.CHALLENGE)]:
        ledger = []
        checks = Counter()
        for x in items:
            sites = expert(x)
            for form in c.FORMS:
                checks.update(challenge(x,form,sites))
            ledger.append(dict(root=x.tree.root,source=c.revision(x.tree),bound_sites=len(sites),
                               changed_sites=len(x.key),wrong_permutations=sum(1 for _ in alternatives(x,sites)),
                               inputs={form:sha256(f.public(x,form).encode()).hexdigest() for form in c.FORMS}))
        result[family] = dict(projects=ledger,wrong_permutations=sum(v['wrong_permutations'] for v in ledger),
                              correct_representations=len(items)*len(c.FORMS),rejections=dict(checks),
                              unchanged_projects=sum(not x.key for x in items),false_approvals=0)
    return dict(scope='Finite synthetic fixtures. No generated patches or execution.',console_qualified=False,
                sources={p.name:procedure.sha(p) for p in (Path(__file__),Path(c.__file__),Path(f.__file__),
                                                            Path(procedure.__file__))},**result)


def shortest(text,pieces,max_piece):
    """Minimum token path on the exact ASCII string, allowing noncanonical segmentation."""
    best = [()]
    for end in range(1,len(text)+1):
        options = [best[i]+(pieces[text[i:end]],) for i in range(max(0,end-max_piece),end)
                   if text[i:end] in pieces and best[i] is not None]
        best.append(min(options,key=len,default=None))
    c.require(best[-1] is not None)
    return best[-1]


def budgets(source):
    """Measure hand-authored targets only. No weights or engine required."""
    encode,tok = render(source)
    decoder = json.loads(tok.to_str())['decoder']
    c.require(decoder==dict(type='ByteLevel',add_prefix_space=False,trim_offsets=False,use_regex=False))
    pieces = {}
    for token in sorted(tok.get_vocab().values()):
        if token not in STOP:
            s = tok.decode([token],skip_special_tokens=False)
            if s and s.isascii():
                pieces[s] = token
    max_piece = max(map(len,pieces))
    result = {}
    for family,items in [('development',f.DEVELOPMENT),('challenge',f.CHALLENGE)]:
        rows = {}
        for x in items:
            row = {}
            for form in c.FORMS:
                text = c.serialize(x.tree,x.key,form).decode('ascii')
                witness = shortest(text,pieces,max_piece)
                canonical = tok.encode(text,add_special_tokens=False).ids
                for path in (witness,canonical):
                    c.require(not set(STOP).intersection(path) and
                              tok.decode(list(path),skip_special_tokens=False)==text)
                c.require(len(witness)<=len(canonical))
                row[form] = dict(input_ids=len(encode(f.public(x,form))),canonical=len(canonical)+1,
                                 minimum=len(witness)+1,fits=len(witness)<64)
            rows[x.tree.root] = row
        result[family] = rows
    return dict(scope='Exact ASCII targets, one stop included. No model predictions.',console_qualified=False,
                decoder=decoder,tokenizer=TOK,template=TEMPLATE,distinct_pieces=len(pieces),**result)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,help='measure fixed target lengths instead of adversarial checks')
    opt = parser.parse_args()
    print(json.dumps(budgets(opt.source) if opt.source else report(),sort_keys=True,indent=2))
