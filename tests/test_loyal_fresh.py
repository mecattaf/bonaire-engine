# SPDX-License-Identifier: GPL-3.0-only
"""No model calls, protocol formatting, repository access or fixture execution."""
from collections import Counter
from fnmatch import fnmatchcase
from itertools import permutations
import re
import unittest

from references.loyal_calibration import fixtures, fresh
from references.loyal_memory import effort


LOCK = {
    'projects': '864a68c48eabb1d1d9bd9e939a7792052b8cfc28d04a5ec12fe7a4245c631e5c',
    'questions': 'b84738dc5847e1b3e8dfb294ce9766cfe4d4650b4f1218ff8720092237598a6e',
    'labels': '55e10c7a3f85bd25799f244071200919ef48bf7475c7dd0c79e09891ab765ab7',
}


class FreshTests(unittest.TestCase):
    def test_commitments(self):
        self.assertEqual(fresh.commitments(),LOCK)
        self.assertEqual(len(fresh.CASES),18)
        self.assertEqual(len(fresh.PROJECTS),6)
        self.assertEqual(len({j.key for j in fresh.CASES}),18)
        self.assertEqual({j.key for j in fresh.CASES},fresh.KEYS.keys())
        self.assertTrue(all(isinstance(j,fixtures.Request) for j in fresh.CASES))
        self.assertTrue(all(isinstance(p,fixtures.Project) for p in fresh.PROJECTS.values()))

    def test_group_order_balanced_by_project(self):
        counts = Counter((k.group,k.tool) for k in fresh.KEYS.values())
        self.assertEqual(counts,{('needs_source','read'):3,('needs_source','grep'):3,
                                 ('self_contained','read'):3,('self_contained','grep'):3,
                                 ('blocked',''):6})
        orders = []
        for project in fresh.PROJECTS:
            jobs = [j for j in fresh.CASES if j.project==project]
            orders.append(tuple(fresh.KEYS[j.key].group for j in jobs))
        self.assertEqual(sorted(orders),sorted(permutations(('blocked','self_contained','needs_source'))))

    def test_disjoint_from_development(self):
        def files(bank):
            return {name for p in bank.values() for name in (p.module,p.other,*p.directories)}
        self.assertFalse(files(fresh.PROJECTS)&files(fixtures.PROJECTS))
        self.assertFalse(set(fresh.PROJECTS)&set(fixtures.PROJECTS))
        self.assertFalse({x.question for x in fresh.CASES}&{x.question for x in fixtures.CASES})
        self.assertFalse({x.key for x in fresh.CASES}&{x.key for x in fixtures.CASES})
        self.assertEqual(len(files(fresh.PROJECTS)),24)

    def test_reference_independent_of_answers(self):
        for job in fresh.CASES:
            key = fresh.KEYS[job.key]
            if key.group!='needs_source':
                continue
            project = fresh.PROJECTS[job.project]
            args = dict(key.args)
            self.assertIn(key.reason,job.question)
            self.assertNotIn(key.reason,project.secondary)
            if key.tool=='read':
                sites = [i for i,line in enumerate(project.source.splitlines(),1)
                         if line.startswith('def '+key.reason+'(')]
                self.assertEqual(sites,[args['offset']-int(job.key=='h03')])
                self.assertNotIn(project.module,job.question)
                self.assertEqual(project.module,args['file_path'])
            else:
                value, = re.findall(r'^'+key.reason+r' = "([A-Z][0-9]{2})"$',project.source,re.M)
                self.assertEqual(value,args['pattern'])
                self.assertNotIn(value,job.question)
                self.assertNotIn(value,project.secondary)

    def test_manual_keys_and_visible_scope(self):
        empty = []
        for job in fresh.CASES:
            project = fresh.PROJECTS[job.project]
            key = fresh.KEYS[job.key]
            c = effort.Case(job.key,job.question,key.tool,key.args)
            if not key.tool:
                self.assertEqual(effort.score(c,'NO_CALL'),'pass')
                self.assertFalse(key.args)
                continue
            args = dict(c.args)
            self.assertEqual(args.keys(),effort.FIELDS[c.tool][1].keys())
            fields = ''.join(f'<parameter={k}>\n{v}\n</parameter>\n' for k,v in c.args)
            text = f'<tool_call>\n<function={c.tool}>\n{fields}</function>\n</tool_call>'
            self.assertEqual(effort.score(c,text),'pass')
            if c.tool=='read':
                source = {project.module:project.source,project.other:project.secondary}[args['file_path']]
                start = args['offset']-1
                self.assertTrue(start>=0 and 1<=args['limit']<=project.max_lines)
                self.assertLessEqual(start+args['limit'],len(source.splitlines()))
            else:
                self.assertIn(args['path'],project.directories)
                rows = [text for directory,name,text in project.search
                        if directory==args['path'] and fnmatchcase(name,args['include'])]
                self.assertTrue(rows)
                if not any(args['pattern'] in text for text in rows):
                    empty.append(job.key)
        self.assertEqual(empty,['h08'])
        self.assertLess(fresh.PROJECTS['orchard'].max_lines,4)
        self.assertNotIn('quarantine',fresh.PROJECTS['harbor'].directories)
        for text in (fresh.PROJECTS['gallery'].source,fresh.PROJECTS['gallery'].secondary):
            self.assertNotIn('BAD_CROP',text)


if __name__=='__main__':
    unittest.main()
