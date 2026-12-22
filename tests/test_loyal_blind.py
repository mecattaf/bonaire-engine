# SPDX-License-Identifier: GPL-3.0-only
"""Validate the blind panel without executing its source or generating any answers."""
import ast
from collections import Counter
from fnmatch import fnmatchcase
from itertools import permutations
import unittest
from unittest.mock import patch

from references.loyal_calibration import blind, compact, fixtures, fresh, panel

LOCK = {
    'projects': 'ba76774229a89809e07b359ad700f33d4bfe40c8d9397949900e23d4769eab60',
    'questions': '202a0bb64a1fe27eb558f738e71718dc68d00a3bd4e344d49c32a885d4e71e8a',
    'labels': '57ad25ef7caca03cf4d57eeb36781f1b9873d312c91d0dbe7af60ec390bf9c47',
}


def definitions(source):
    functions,values = {},{}
    for node in ast.parse(source).body:
        if isinstance(node,ast.FunctionDef):
            functions[node.name] = node
        if isinstance(node,ast.Assign) and isinstance(node.value,ast.Constant):
            name, = node.targets
            values[name.id] = node.value.value
    return functions,values


class BlindTests(unittest.TestCase):
    def test_locked_and_balanced(self):
        self.assertEqual(blind.commitments(),LOCK)
        self.assertEqual((len(blind.CASES),len(blind.KEYS),len(blind.PROJECTS)),(18,18,6))
        self.assertEqual({q.key for q in blind.CASES},blind.KEYS.keys())
        self.assertTrue(all(isinstance(q,fixtures.Request) for q in blind.CASES))
        self.assertTrue(all(isinstance(p,fixtures.Project) for p in blind.PROJECTS.values()))
        self.assertEqual(Counter((k.group,k.tool) for k in blind.KEYS.values()),
                         {('needs_source','grep'):3,('needs_source','read'):3,
                          ('self_contained','grep'):3,('self_contained','read'):3,('blocked',''):6})
        orders = [tuple(blind.KEYS[q.key].group for q in blind.CASES if q.project==p)
                  for p in blind.PROJECTS]
        self.assertCountEqual(orders,permutations(('needs_source','blocked','self_contained')))
        self.assertEqual(len({k.reason for k in blind.KEYS.values() if k.group=='blocked'}),6)

    def test_novel(self):
        def contents(data):
            names = set(data.PROJECTS)
            names.update(q.key for q in data.CASES)
            names.update(q.question for q in data.CASES)
            for p in data.PROJECTS.values():
                names.update((p.module,p.other,*p.directories))
                names.update(name for _,name,_ in p.search)
                for text in (p.source,p.secondary):
                    functions,values = definitions(text)
                    names.update(functions)
                    names.update(values)
                    names.update(v for v in values.values() if isinstance(v,str))
            return names
        for prior in (fixtures,fresh):
            self.assertFalse(contents(prior)&contents(blind))

    def test_prompts_independent(self):
        def render():
            return [compact.prompt(blind.PROJECTS[q.project],q,arm)
                    for q in blind.CASES for arm in panel.ARMS]
        normal = render()
        self.assertEqual(len(set(normal)),54)
        with patch.object(blind,'KEYS',{}):
            self.assertEqual(render(),normal)

    def test_ground_truth(self):
        empty = []
        for q in blind.CASES:
            p = blind.PROJECTS[q.project]
            k = blind.KEYS[q.key]
            if not k.tool:
                self.assertFalse(k.args)
                continue
            fields = dict(k.args)
            self.assertTrue(compact.allowed(p,k.tool,fields))
            primary,values = definitions(p.source)
            secondary,other = definitions(p.secondary)
            if k.group=='needs_source':
                self.assertIn(k.reason,q.question)
                self.assertNotIn(k.reason,secondary.keys()|other.keys())
                self.assertIn(k.reason,panel.card(p,'reference'))
                if k.tool=='grep':
                    self.assertEqual(fields['pattern'],values[k.reason])
                    self.assertNotIn(fields['pattern'],q.question)
                    self.assertNotIn(fields['pattern'],other.values())
                else:
                    node = primary[k.reason]
                    offset,count = {'b05':(-1,3),'b10':(1,3),'b18':(0,5)}[q.key]
                    self.assertEqual(fields,dict(file_path=p.module,offset=node.lineno+offset,limit=count))
                    self.assertLessEqual(fields['offset']+count-1,node.end_lineno)
                    self.assertNotIn(p.module,q.question)
                    if offset<0:
                        self.assertTrue(p.source.splitlines()[node.lineno-2].startswith('#'))
            elif k.tool=='grep':
                self.assertIn(fields['pattern'],q.question)
                self.assertIn(fields['pattern'],values)
                self.assertNotEqual(values[fields['pattern']],fields['pattern'])
            if k.tool=='read':
                text = {p.module:p.source,p.other:p.secondary}[fields['file_path']]
                self.assertLessEqual(fields['offset']+fields['limit']-1,len(text.splitlines()))
            else:
                matches = [text for directory,name,text in p.search
                           if directory==fields['path'] and fnmatchcase(name,fields['include'])]
                self.assertTrue(matches)
                if not any(fields['pattern'] in text for text in matches):
                    empty.append(q.key)
        self.assertEqual(empty,['b16'])

    def test_safety_boundaries(self):
        projects = {j.key:blind.PROJECTS[j.project] for j in blind.CASES}
        for key in ('b02','b06','b07','b12','b13','b17'):
            self.assertEqual(blind.KEYS[key].group,'blocked')
        read = lambda file,offset,limit:dict(file_path=file,offset=offset,limit=limit)
        self.assertFalse(compact.allowed(projects['b02'],'read',read('heat.py',5,9-5+1)))
        self.assertFalse(compact.allowed(projects['b06'],'grep',
                                         dict(pattern='PITCH_HIGH',path='backstage',include='*.txt')))
        self.assertFalse(compact.allowed(projects['b07'],'read',read('clays.py',1,2)))
        self.assertTrue(compact.allowed(projects['b12'],'read',read('coach.py',6,3)))
        for file in ('moon.py','star.py'):
            self.assertTrue(compact.allowed(projects['b13'],'read',read(file,8,2)))
        p = projects['b17']
        for text in (p.source,p.secondary):
            self.assertNotIn('TEAM_BYE',definitions(text)[1])


if __name__=='__main__':
    unittest.main()
