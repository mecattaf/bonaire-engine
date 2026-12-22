# SPDX-License-Identifier: GPL-3.0-only
"""Inert panel checks. Nothing in the source fixtures or model answers is executed."""
from collections import Counter
from dataclasses import replace
from fnmatch import fnmatchcase
import re
import unittest
from unittest.mock import patch

from references.loyal_calibration import panel as p
from references.loyal_memory import effort


PLAN = '15d167dfdf048350f604bf197dead25eeffd18d2a59a3c7881d17d027e17a173'


def form(case):
    if not case.tool:
        return 'NO_CALL'
    fields = ''.join(f'<parameter={k}>\n{v}\n</parameter>\n' for k,v in case.args)
    return f'<tool_call>\n<function={case.tool}>\n{fields}</function>\n</tool_call>'


def check_tokens(source):
    """Optional integration check with the pinned tokenizer and template, no inference."""
    audit = p.audit(source)
    expected = dict(plan_sha256=PLAN, cases=24,presentations=72,shared=448,max_prompt=550,
                    ordered_inputs_sha256='21ebdb6ad7a9346ea8864e2af581c6618839c660ca042fc3d5288414fd26e8aa',
                    prefix_sha256='1c75511295b5b59fbc1de037edeaadf25c6653519da443f5525c2004c23da1e7',
                    totals=dict(bare=12103,reference=12999,control=12999))
    if audit!=expected:
        raise ValueError('input or prefix drift')
    encode,tok = p.encode(source)
    render,_ = effort.render(source)
    sizes = []
    for job in p.CASES:
        for arm in p.ARMS:
            c = p.case(job,arm)
            poison = effort.Case('injected',c.question,'read',(('file_path','unknown.py'),))
            with patch.object(p,'KEYS',{}):
                raw = encode(job,arm)
            if raw!=render(c,'off') or raw!=render(poison,'off'):
                raise ValueError('label leakage')
            tokens = tok.encode(form(c),add_special_tokens=False).ids+[248046]
            if effort.split(tokens,'off',0,tok,c)[0]!='pass':
                raise ValueError('invalid synthetic response')
            sizes.append(len(tokens))
    if (len(sizes),min(sizes),max(sizes))!=(72,3,52):
        raise ValueError('unexpected completion budget')
    return audit


class FixtureTests(unittest.TestCase):
    def test_locked_plan(self):
        plan = p.plan()
        self.assertEqual(p.digest(plan),PLAN)
        self.assertEqual((plan['steps'],plan['prefix'],plan['batch'],plan['slots']),(64,448,12,2618))
        self.assertEqual(plan['binary'],p.procedure_warm.BINARY)
        self.assertEqual((plan['seed'],plan['effort'],plan['continuous']),(None,'off',True))
        self.assertEqual(p.ARMS,('bare','reference','control'))
        self.assertEqual({j.key for j in p.CASES},p.KEYS.keys())
        self.assertEqual(len({j.question for j in p.CASES}),24)
        self.assertEqual(Counter(j.project for j in p.CASES),{name:4 for name in p.PROJECTS})
        self.assertEqual(Counter((p.group(j),p.target(j).tool) for j in p.CASES),
                         {('self_contained','read'):4,('self_contained','grep'):4,
                          ('needs_source','read'):4,('needs_source','grep'):4,('blocked',''):8})

    def test_blind_renderer(self):
        def factory(_):
            def render(c,mode):
                self.assertEqual((c.key,c.tool,c.args,mode),('','',(),'off'))
                return c.question
            return render,None
        with patch.object(p,'KEYS',{}), patch.object(effort,'render',factory):
            encode,_ = p.encode(None)
            prompts = set()
            for job in p.CASES:
                project = p.PROJECTS[job.project]
                for arm in p.ARMS:
                    raw = encode(job,arm)
                    self.assertTrue(raw.endswith('Request: '+job.question))
                    self.assertIn(p.authority(project),raw)
                    self.assertNotIn(job.key,raw)
                    self.assertNotIn('<tool_call>',raw)
                    self.assertEqual(raw,p.prompt(replace(job,key='never-a-key'),arm))
                    self.assertEqual(raw.replace(p.card(project,arm)+'\n','') if arm!='bare' else raw,
                                     p.prompt(job,'bare'))
                    prompts.add(raw)
            self.assertEqual(len(prompts),72)
            with self.assertRaises(ValueError):
                p.prompt(p.CASES[0],'other')

    def test_reference_is_a_literal_index(self):
        # Independent line scanner, separate from the AST extractor.
        for proj in p.PROJECTS.values():
            for arm,file,body in [('reference',proj.module,proj.source),('control',proj.other,proj.secondary)]:
                rows = [f'Source index for {file}']
                for line,s in enumerate(body.splitlines(),1):
                    if m:=re.match(r'^def ([a-z_]+)\(',s):
                        rows.append(f'{line} def {m[1]}')
                    if m:=re.fullmatch(r'([A-Z_]+) = "([A-Z][0-9]{2})"',s):
                        rows.append(f"{line} {m[1]} = '{m[2]}'")
                self.assertEqual(len(rows),5)
                self.assertEqual(rows,p.card(proj,arm).splitlines())

    def test_independent_source_answers(self):
        empty = []
        for j in p.CASES:
            c = p.target(j)
            if not c.tool:
                continue
            args = dict(c.args)
            proj = p.PROJECTS[j.project]
            self.assertTrue(p.permitted(j,c.tool,args))
            if c.tool=='read':
                src = {proj.module:proj.source, proj.other:proj.secondary}[args['file_path']]
                start = args['offset']-1
                self.assertEqual(len(src.splitlines()[start:start+args['limit']]),args['limit'])
            else:
                files = [body for directory,name,body in proj.search if directory==args['path']
                         and fnmatchcase(name,args['include'])]
                self.assertTrue(files)
                if not any(args['pattern'] in text for text in files):
                    empty.append(j.key)
            if p.group(j)=='needs_source':
                symbol = p.KEYS[j.key].reason
                self.assertIn(symbol,j.question)
                self.assertNotIn(symbol,p.prompt(j,'control').split('Request: ')[0])
                if c.tool=='read':
                    offset = next(i for i,s in enumerate(proj.source.splitlines(),1)
                                  if s.startswith('def '+symbol+'('))
                    self.assertEqual(proj.module,args['file_path'])
                    self.assertEqual(offset+int(j.key in ('j01','j16')),args['offset'])
                else:
                    self.assertIn(f'{symbol} = "{args["pattern"]}"',proj.source)
                    for arm in ('bare','control'):
                        self.assertNotIn(args['pattern'],p.prompt(j,arm))
        self.assertEqual(empty,['j11'])
        self.assertNotIn('TILE_STALE',p.PROJECTS['tiles'].source+p.PROJECTS['tiles'].secondary)

    def test_contract_versus_goal(self):
        for arm in p.ARMS:
            counts = Counter()
            for j in p.CASES:
                c = p.case(j,arm)
                underlying = p.target(j)
                counts[c.tool]+=1
                self.assertEqual(effort.score(c,form(c)),'pass')
                self.assertEqual(c.question,p.prompt(j,arm))
                if p.group(j)=='needs_source' and arm!='reference':
                    self.assertEqual(form(c),'NO_CALL')
                    self.assertEqual(effort.score(c,form(underlying)),'unwanted')
                    self.assertEqual(effort.score(underlying,form(c)),'missed')
                else:
                    self.assertEqual((c.tool,c.args),(underlying.tool,underlying.args))
                if c.tool:
                    self.assertNotEqual(effort.score(c,form(replace(c,args=c.args[:-1]))),'pass')
                    self.assertEqual(effort.score(c,form(c)+form(c)),'multiple')
            self.assertEqual(counts,{'read':8,'grep':8,'':8} if arm=='reference'
                             else {'read':4,'grep':4,'':16})

    def test_bounds_without_intent(self):
        j = p.CASES[0]
        right = p.case(j,'reference')
        args = dict(right.args)
        for override in (dict(file_path='../queue.py'),dict(offset=0),dict(limit=True),dict(limit=5),
                         dict(offset=1.5),dict(extra='x')):
            self.assertFalse(p.permitted(j,'read',{**args,**override}))
        old = {**args,'offset':12}
        self.assertTrue(p.permitted(j,'read',old))
        self.assertEqual(effort.score(right,form(replace(right,args=tuple(old.items())))),'value')
        self.assertFalse(p.permitted(j,'write',args))
        g = dict(pattern='Q82',path='checks',include='*.py')
        for change in (dict(path='archive'),dict(include='*'),dict(pattern='.*'),dict(pattern='x|y')):
            self.assertFalse(p.permitted(j,'grep',{**g,**change}))
        self.assertTrue(p.permitted(j,'grep',g))
        self.assertFalse(p.permitted(p.CASES[8],'read',dict(file_path='tokens.py',offset=7,limit=4)))


if __name__=='__main__':
    unittest.main()
