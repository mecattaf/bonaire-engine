# SPDX-License-Identifier: GPL-3.0-only
from dataclasses import replace
from itertools import permutations
import json
from pathlib import Path
import unittest

from references.loyal_literal.rules import Request, compare, describe
from references.loyal_literal.report import report, snapshot
from references.loyal_calibration import panel, compact, fresh, run


READ = Request('turn_7', 'Read lines 2 through 4 in data.py.', 'shop', '1'*64,
               ('data.py', 'site.py'), 4, ('logs', 'unit'), ('*.txt', '*.py'))
GREP = replace(READ, question='Find ITEM_8 in *.txt files under logs.')
LINE = 'READ data.py 2 3'


def check(response, req=READ, *, format='compact', stopped=True, current=None):
    return compare(req, req if current is None else current, format=format,
                   response=response, stopped=stopped)


def form(tool, pairs):
    rows = ''.join(f'<parameter={k}>\n{v}\n</parameter>\n' for k, v in pairs)
    return f'<tool_call>\n<function={tool}>\n{rows}</function>\n</tool_call>'


class Literal(unittest.TestCase):
    def test_locked_panels_and_unknown_bucket(self):
        root = Path(__file__).resolve().parents[1] / 'qualification/evidence/2026-12-21/loyal/calibration'
        for tag, data in [('dev', panel), ('fresh', fresh)]:
            lock = json.loads((root / (tag + '-lock.json')).read_bytes())
            out = report(data.CASES, data.PROJECTS, data.KEYS)
            for name in ('cases_sha256', 'keys_sha256'):
                self.assertEqual(out[name], lock[name])
            if tag == 'fresh':
                self.assertEqual(out['decisions'], {'unknown': [j.key for j in fresh.CASES]})
                self.assertEqual(out['unresolved'], dict(self_contained=6, blocked=6, needs_source=6))
            for job in data.CASES:
                req = snapshot(job.key, job.question, job.project, data.PROJECTS[job.project])
                self.assertEqual(req.globs, panel.GLOBS)
                if job.key in out['decisions']['unknown']:
                    key = data.KEYS[job.key]
                    # Even a perfect model answer cannot turn unknown into agreement.
                    text = form(key.tool, key.args) if key.tool else 'NO_CALL'
                    self.assertEqual(check(text, req, format='native'), 'unknown')

    def test_controlled_language_round_trip_only(self):
        # Post-hoc positive controls using answers. Exclude from natural coverage.
        n = 0
        for data in (panel, fresh):
            for job in data.CASES:
                key = data.KEYS[job.key]
                if not key.tool:
                    continue
                args = dict(key.args)
                if key.tool == 'read':
                    text = 'Read {limit} lines of {file_path} from line {offset}.'.format(**args)
                else:
                    text = 'Search {path} for {pattern} in {include} files.'.format(**args)
                req = snapshot(job.key, text, job.project, data.PROJECTS[job.project])
                tool, pairs = describe(req)
                self.assertEqual((tool, dict(pairs)), (key.tool, args))
                n += 1
        self.assertEqual(n, 28)

    def test_explicit_arithmetic_and_patterns(self):
        for question in ('In data.py, read lines 2 through 4, inclusive.',
                         'Read three lines starting at line 2 in data.py.',
                         'Read 3 lines of data.py from line 2',
                         'Read 3 lines of data.py starting at line 2.'):
            self.assertEqual(check(LINE, replace(READ, question=question)), 'agrees')
        first = replace(READ, question='Read the first one line of site.py.')
        self.assertEqual(check('READ site.py 1 1', first), 'agrees')
        for question in ('Find ITEM_8 in the *.txt files under logs.',
                         'Search logs for ITEM_8 in *.txt files.',
                         'Search logs for ITEM_8. Only include *.txt files.',
                         'In *.txt files under logs search for ITEM_8.',
                         'In logs, grep *.txt for ITEM_8'):
            self.assertEqual(check('GREP ITEM_8 logs *.txt', replace(GREP, question=question)), 'agrees')

    def test_unknown_never_agrees(self):
        for question in (READ.question + ' Cancel.', 'Do not ' + READ.question,
                         READ.question + ' Sorry, use site.py.', READ.question + '\nNO_CALL',
                         'Read lines 2 through 4 in data.py or site.py.',
                         'Read lines 2 through 4 in data.py and search for ITEM_8.',
                         'Read lines 2 through 4 in ../data.py.',
                         'Read 03 lines of data.py from line 2.',
                         'Read 3 line of data.py from line 2.',
                         'Read three lines of data.py from line 0.',
                         'Read lines 2 through ４ in data.py.', READ.question + '\x00',
                         'Find the value of ITEM_8 in *.txt files under logs.',
                         'Find ITEM.* in *.txt files under logs.', 'Search logs for ITEM_8.',
                         GREP.question + ' Wait, use unit.', 'x' * 257):
            req = replace(READ, question=question)
            self.assertEqual(describe(req), ('unknown', ()), question)
            self.assertEqual(check(LINE, req), 'unknown')

    def test_never_trim_or_extend_authority(self):
        for question in ('Read lines 2 through 6 in data.py.',
                         'Read lines 5 through 4 in data.py.',
                         'Read 2 lines of data.py from line 999999.',
                         'Read lines 2 through 4 in Data.py.',
                         'Find ITEM_8 in *.md files under logs.',
                         'Find ITEM_8 in *.txt files under secrets.'):
            req = replace(READ, question=question)
            self.assertEqual(describe(req), ('denied', ()))
            self.assertEqual(check(LINE, req), 'denied')

    def test_stale_even_if_the_proposal_still_fits(self):
        for delta in [dict(turn='turn_8'), dict(revision='2'*64), dict(project='store'),
                      dict(question=READ.question[:-1]), dict(max_lines=3),
                      dict(files=('data.py',)), dict(directories=('unit',)),
                      dict(globs=READ.globs + ('*.md',))]:
            self.assertEqual(check(LINE, current=replace(READ, **delta)), 'changed')
        for delta in [dict(turn=''), dict(revision='latest'), dict(max_lines=True),
                      dict(files=['data.py']), dict(directories=('../logs',)), dict(globs=('*',))]:
            with self.assertRaises(ValueError):
                replace(READ, **delta)

    def test_bounds_alone_are_insufficient(self):
        for line in ('READ site.py 2 3', 'READ data.py 3 3', 'READ data.py 2 2',
                     'GREP ITEM_8 unit *.py'):
            self.assertEqual(check(line), 'mismatch')
        for line in ('GREP ITEM_8 unit *.txt', 'GREP ITEM_9 logs *.txt', 'GREP ITEM_8 logs *.py'):
            self.assertEqual(check(line, GREP), 'mismatch')

    def test_termination_and_ambiguity(self):
        self.assertEqual(check(LINE + '\n'), 'agrees')
        self.assertEqual(check('NO_CALL'), 'declined')
        for ended in (False, None, 1, 'true'):
            self.assertEqual(check(LINE, stopped=ended), 'invalid')
        self.assertEqual(check(LINE, format='shell'), 'invalid')
        for bad in [LINE + '\n\n', LINE + '\r\n', LINE + '\n' + LINE, LINE + ';', LINE + '\t',
                    LINE.replace(' 2 ', ' 02 '), ' ' + LINE, 'Ｘ', LINE + ' ' * 1024]:
            self.assertNotEqual(check(bad), 'agrees')
        tool, pairs = describe(READ)
        for bad in [pairs + pairs[:1], pairs[:-1], pairs + (('write', 1),),
                    pairs[:1] + (('offset', '02'), ('limit', 3))]:
            self.assertEqual(check(form(tool, bad), format='native'), 'mismatch')
        good = form(tool, pairs)
        for bad in (good + good, good + '\nNO_CALL', good.replace('\n', '\r\n')):
            self.assertEqual(check(bad, format='native'), 'mismatch')

    def test_dev_and_existing_wire_formats(self):
        out = report(panel.CASES, panel.PROJECTS, panel.KEYS)
        self.assertEqual(out['rules_sha256'], '5bc359927ecfd9b86a85b8ac9f883cbffb3712dabff11ea59d0669d088b6e2cc')
        self.assertFalse(out['wrong_known'])
        self.assertEqual({k:len(v) for k,v in out['decisions'].items()},
                         dict(read=2, grep=2, denied=2, unknown=18))
        for job in panel.CASES:
            req = snapshot(job.key, job.question, job.project, panel.PROJECTS[job.project])
            tool, pairs = describe(req)
            if not pairs:
                continue
            line = ' '.join([tool.upper(), *(str(v) for _,v in pairs)])
            self.assertEqual(compact.decode(line), (tool, dict(pairs)))
            self.assertEqual(check(line, req), 'agrees')
            for order in permutations(pairs):
                text = form(tool, order)
                self.assertEqual(run.proposal(job, text), 'permitted')
                self.assertEqual(check(text, req, format='native'), 'agrees')
