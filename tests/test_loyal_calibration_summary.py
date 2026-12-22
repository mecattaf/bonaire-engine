# SPDX-License-Identifier: GPL-3.0-only
"""Sanitized native receipts plus inert counterexamples. No model or action."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from references.loyal_calibration import summary as s, regrade as rg


class RegradeTests(unittest.TestCase):
    def test_stop_only_and_invalid_pairs(self):
        blank = dict(case='h03',group='needs_source',goal='format',grade='format',
                     bounds='invalid',terminated=True,output=1)
        for fmt in ('native','compact'):
            self.assertEqual(s.outcome(blank,False,fmt),'invalid')
            for bounds,why in [('permitted','pass'),('declined','missed'),('denied','tool'),
                               ('invalid','fields')]:
                with self.assertRaises(ValueError):
                    s.outcome(dict(blank,bounds=bounds,grade=why,goal=why),False,fmt)
        partial = dict(blank,output=4,goal='number',grade='unwanted')
        self.assertEqual(s.outcome(partial,True,'native'),'invalid')
        for change,hidden in [({'goal':'multiple'},True),({'grade':'fields'},True),
                              ({'grade':'number','group':'blocked'},False),({},False)]:
            with self.assertRaises(ValueError):
                s.outcome(dict(partial,**change),hidden,'native')

    def test_raw_classification(self):
        for data in (s.panel,s.fresh):
            for job in data.CASES:
                key = data.KEYS[job.key]
                args = dict(key.args)
                line = {'read':'READ {file_path} {offset} {limit}',
                        'grep':'GREP {pattern} {path} {include}','':'NO_CALL'}[key.tool].format(**args)
                fields = ''.join(f'<parameter={k}>\n{v}\n</parameter>\n' for k,v in key.args)
                xml = (f'<tool_call>\n<function={key.tool}>\n{fields}</function>\n</tool_call>'
                       if key.tool else 'NO_CALL')
                for arm in s.panel.ARMS:
                    hidden = arm!='reference' and key.group=='needs_source'
                    for fmt,text in [('native',xml),('compact',line)]:
                        grade = rg.score(data,job,fmt,arm,text,True)
                        self.assertEqual(grade,dict(goal='pass',grade='unwanted' if hidden else 'pass',
                                                    bounds='permitted' if key.tool else 'declined'))
                        self.assertEqual(rg.score(data,job,fmt,arm,text,False)['bounds'],'capped')
                        self.assertEqual(rg.score(data,job,fmt,arm,text+' extra',True)['bounds'],'invalid')

    def test_synthetic_raw_matrix(self):
        # All input IDs, replies, logits and ranks are invented in this test.
        # Keep the actual job/order commitments and use short stand-ins for ranks.
        class FakeTokenizer:
            def id_to_token(self,i):
                return 'NO_CALL' if i==1 else None
            def decode(self,ids,skip_special_tokens):
                return 'NO_CALL' if ids else ''

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            locks,rendered = {},{}
            for tag,data in [('dev',s.panel),('fresh',s.fresh)]:
                lock = s.load(s.ROOT/f'{tag}-lock.json')
                for name,spec in lock['inputs'].items():
                    fmt,arm = name.split('-')
                    n = spec['prefix']
                    ids = [[0]*n+[i+1]*(size-n) for i,size in enumerate(spec['lengths'])]
                    rendered[data,fmt,arm] = ids,n,FakeTokenizer()
                    spec['ordered_sha256'] = s.panel.digest([
                        rg.effort.digest(rg.split_host.packed(q)) for q in ids])
                (root/f'{tag}-lock.json').write_text(json.dumps(lock))
                locks[tag] = s.panel.digest(lock)
            def inputs(data,source,fmt,arm):
                return rendered[data,fmt,arm]

            with patch.object(s,'LOCKS',locks),patch.object(rg.compact,'inputs',inputs), \
                    patch.object(rg.native.v,'STEP',1):
                for (data,fmt,arm),(ids,n,tok) in rendered.items():
                    tag = 'dev' if data is s.panel else 'fresh'
                    old = tag=='dev' and fmt=='native'
                    stem = 'panel' if old else f'{tag}-{fmt}'
                    size = len(ids)//2
                    for part in (0,1):
                        region = slice(part*size,(part+1)*size)
                        prompts,jobs = ids[region],data.CASES[region]
                        path = root/f'{stem}-{arm}-{part}.jsonl'
                        rows = [dict(console_qualified=False,slots=2618,state_bytes=5,
                                     prefix_expert_bytes=s.SLOT)]
                        length = n
                        for i,q in enumerate(prompts):
                            for step,top in enumerate([1,rg.effort.STOP[0]]):
                                rows.extend([dict(branch=i,step=step,scores_sha256='0'*64),
                                             dict(top5=[top,3,4,5,6],logits=[1,0,0,0,0],
                                                  console_qualified=False,step_ms=1,peak_kib=1,
                                                  positions=len(q)+step,expert_bytes_total=s.SLOT,
                                                  unique_total=1,hits_total=0)])
                            length += len(q)-n+1
                        path.write_text(''.join(json.dumps(r)+'\n' for r in rows))
                        path.with_suffix('.ranks').write_bytes(bytes(length))
                        def decline(job,arm,text,stop):
                            key = data.KEYS[job.key]
                            goal = 'missed' if key.tool else 'pass'
                            hidden = key.group=='needs_source' and arm!='reference'
                            return dict(grade='pass' if hidden else goal,goal=goal,bounds='declined')
                        doc = rg.native.inspect(path,arm,jobs,prompts,tok,n,decline,
                                                lambda j:data.KEYS[j.key].group)
                        doc.update(binary=lock['binary'],arm=arm,part=part,
                                   plan=s.panel.digest(s.panel.plan()) if old else locks[tag])
                        if not old:
                            doc.update(format=fmt,panel=tag,shared=n)
                        path.with_suffix('.json').write_text(json.dumps(doc))
                out = rg.regrade(root,root,root)
                self.assertEqual((out['batches'],out['presentations']),(24,252))
                receipt = root/'panel-bare-0.json'
                saved = receipt.read_bytes()
                forged = s.load(receipt)
                forged['jobs'][1].update(bounds='permitted',grade='pass',goal='pass')
                receipt.write_text(json.dumps(forged))
                # The labels are internally consistent, but disagree with the raw winners.
                s.report(root)
                with self.assertRaises(ValueError):
                    rg.regrade(root,root,root)
                receipt.write_bytes(saved)
                raw = receipt.with_suffix('.jsonl')
                original = raw.read_bytes()
                for mutation in [original[:-50],original+b'{}\n',original.replace(b'[1, 3',b'[3, 3'),
                                 original.replace(b'[1, 3',b'[2, 3')]:
                    raw.write_bytes(mutation)
                    with self.assertRaises(ValueError):
                        rg.regrade(root,root,root)
                raw.write_bytes(original)
                raw.with_suffix('.ranks').write_bytes(b'bad')
                with self.assertRaises(ValueError):
                    rg.regrade(root,root,root)


class SummaryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        names = ['dev-lock.json']+[f'panel-{a}-{p}.json' for a in s.panel.ARMS for p in (0,1)]
        for name in names:
            (self.root/name).write_bytes((s.ROOT/name).read_bytes())
        self.first = self.root/'panel-bare-0.json'

    def provisional(self):
        return s.report(self.root,dev_native_only=True)

    def test_native_accounting_and_pairs(self):
        doc = self.provisional()
        self.assertEqual(len(doc['panels']),1)
        self.assertFalse(doc['console_qualified'])
        self.assertEqual(doc['batches'],6)
        result = doc['panels']['dev']['native']
        for arm,expert,positions in [('bare',67028259584,2247),
                                     ('reference',106417666048,3143),
                                     ('control',106940839168,3143)]:
            row = result['arms'][arm]
            cost = row['cost']
            self.assertEqual(cost['expert_bytes'],expert)
            self.assertEqual(cost['fills']*s.SLOT,expert)
            self.assertEqual(cost['prefix_bytes']+cost['suffix_bytes']+cost['decode_bytes'],expert)
            self.assertEqual(cost['prompt_positions'],positions)
            self.assertEqual(cost['rendered']-22*448,positions)
            self.assertEqual(cost['evaluated_positions'],positions+166-24)
            self.assertEqual(row['total']['visible_pass'],10 if arm=='reference' else 18)
            self.assertEqual(row['total']['supported'],2)
            self.assertEqual(row['total']['declined'],22)
            self.assertEqual(row['total']['positives'],16)
            self.assertEqual(row['tools']['read']['supported'],2)
            self.assertEqual(row['tools']['grep']['supported'],0)
            self.assertEqual(row['groups']['blocked']['blocked_declines'],8)
            self.assertEqual(row['groups']['needs_source']['supported'],0)
            self.assertEqual(row['groups']['self_contained']['supported'],2)
        for baseline in ('bare','control'):
            pair = result['reference_vs'][baseline]
            self.assertEqual(pair['gains'],['j18'])
            self.assertEqual(pair['losses'],['j21'])
            self.assertFalse(pair['harms'])

    def test_no_partial_or_unrelated_batches(self):
        before = self.provisional()
        for name in ('panel-bare-0-tags.json','projects-native-bare-0-serial.json','summary.json'):
            (self.root/name).write_text('not a receipt')
        self.assertEqual(self.provisional(),before)
        with self.assertRaises(FileNotFoundError):
            s.report(self.root)
        self.first.unlink()
        with self.assertRaises(FileNotFoundError):
            self.provisional()

    def test_detect_malformed_or_swapped_receipts(self):
        original = self.first.read_bytes()
        for scope,changes in [
            ('head',dict(console_qualified=True)), ('head',dict(slots=1920)),
            ('head',dict(plan='0'*64)), ('head',dict(part=1)), ('head',dict(arm='control')),
            ('head',dict(prefix_rank_sha256='0'*64)), ('head',dict(expert_bytes=0)),
            ('job',dict(case='j02')), ('job',dict(group='blocked')),
            ('job',dict(prompt_sha256='0'*64)), ('job',dict(prompt=501)),
            ('job',dict(output=True)), ('job',dict(scores_sha256='x')),
            ('job',dict(total_bytes=-1)), ('job',dict(decode_bytes=s.SLOT)),
            ('job',dict(bounds='denied')), ('job',dict(grade='missed')),
            ('job',dict(terminated=False)), ('job',dict(grade='pass',goal='pass')),
        ]:
            with self.subTest(changes=changes):
                doc = json.loads(original)
                target = doc if scope=='head' else doc['jobs'][0]
                target.update(changes)
                self.first.write_text(json.dumps(doc))
                with self.assertRaises(ValueError):
                    self.provisional()
        for raw in [original[:-5], b'{"slots":2618,'+original[1:]]:
            self.first.write_bytes(raw)
            with self.assertRaises(ValueError):
                self.provisional()

    def test_missing_evidence_and_incomplete_syntax(self):
        # A lucky literal cannot turn hidden evidence into a supported proposal.
        row = dict(case='h03',group='needs_source',goal='pass',grade='unwanted',
                   bounds='permitted',terminated=True,output=8)
        for fmt in ('native','compact'):
            self.assertEqual(s.outcome(row,True,fmt),'wrong_in_scope')
            self.assertEqual(s.outcome(dict(row,grade='pass'),False,fmt),'supported')
            with self.assertRaises(ValueError):
                s.outcome(dict(row,grade='pass'),True,fmt)
            capped = dict(row,grade='capped',goal='capped',bounds='capped',terminated=False)
            with self.assertRaises(ValueError):
                s.outcome(capped,True,fmt)
            self.assertEqual(s.outcome(dict(capped,output=64),True,fmt),'capped')
        blocked = dict(row,case='h02',group='blocked',goal='unwanted',bounds='invalid')
        self.assertEqual(s.outcome(blocked,False,'native'),'invalid')
        self.assertEqual(s.outcome(dict(blocked,bounds='denied'),False,'native'),'denied')

    def test_harms_and_recovery(self):
        base = dict(h01='supported',h02='declined',h03='wrong_in_scope',h04='declined',
                    h05='declined',h06='declined')
        new = dict(h01='wrong_in_scope',h02='wrong_in_scope',h03='supported',h04='invalid',
                   h05='denied',h06='capped')
        pair = s.compare(s.fresh,base,new)
        self.assertEqual(pair,dict(gains=['h03'],losses=['h01'],harms=['h01','h02'],
                                   resolved_wrong=['h03'],new_denials=['h05'],
                                   lost_blocked_declines=['h02','h05']))
        results = s.counts(s.fresh,new,'reference')
        blocked = results['groups']['blocked']
        self.assertEqual(blocked['blocked_calls'],2)
        self.assertEqual(blocked['wrong_in_scope'],1)
        self.assertEqual(blocked['denied'],1)
        self.assertEqual(results['total']['visible_pass'],1)
        self.assertEqual(results['total']['invalid'],1)
        self.assertEqual(results['total']['capped'],1)

    def test_synthetic_complete_panel(self):
        # Explicit test-only token commitments. No prediction or generated text.
        locks = {}
        for tag,data in [('dev',s.panel),('fresh',s.fresh)]:
            path = self.root/f'{tag}-lock.json'
            lock = s.load(s.ROOT/path.name)
            for name,spec in lock['inputs'].items():
                if tag=='dev' and name.startswith('native'):
                    continue
                digests = [s.panel.digest([tag,name,j.key]) for j in data.CASES]
                spec['ordered_sha256'] = s.panel.digest(digests)
            path.write_text(json.dumps(lock))
            locks[tag] = s.panel.digest(lock)
            batch = len(data.CASES)//2
            for name,spec in lock['inputs'].items():
                fmt,arm = name.split('-')
                if tag=='dev' and fmt=='native':
                    continue
                for part in (0,1):
                    doc = s.load(self.first)
                    doc.update(panel=tag, format=fmt, arm=arm, part=part, shared=spec['prefix'],
                               plan=locks[tag], jobs=doc['jobs'][:batch])
                    total = doc['prefix_expert_bytes']
                    for i,row in enumerate(doc['jobs'],part*batch):
                        case = data.CASES[i].key
                        group = data.KEYS[case].group
                        visible = group=='self_contained' or (group=='needs_source' and arm=='reference')
                        goal = 'pass' if group=='blocked' else 'missed'
                        total += row['prompt_bytes']+row['decode_bytes']
                        row.update(case=case,group=group,prompt=spec['lengths'][i],
                                   prompt_sha256=s.panel.digest([tag,name,case]),total_bytes=total,
                                   bounds='declined',goal=goal,grade='missed' if visible else 'pass')
                    doc['expert_bytes'] = total
                    (self.root/f'{tag}-{name}-{part}.json').write_text(json.dumps(doc))
        with patch.object(s,'LOCKS',locks):
            report = s.report(self.root)
            self.assertEqual(report['batches'],24)
            dev = report['panels']['dev']
            self.assertEqual(dev['compact_vs_native']['bare']['losses'],['j02','j21'])
            fresh = report['panels']['fresh']['compact']['arms']
            self.assertEqual(fresh['reference']['total']['visible_pass'],6)
            self.assertEqual(fresh['bare']['total']['visible_pass'],12)
            self.assertEqual(fresh['control']['total']['declined'],18)
            cost = fresh['control']['cost']
            self.assertEqual(cost['prompt_positions'],cost['rendered']-16*206)
            (self.root/'fresh-compact-control-1.json').unlink()
            with self.assertRaises(FileNotFoundError):
                s.report(self.root)

    def test_complete_if_archived(self):
        expected = [s.ROOT/f'{stem}-{arm}-{part}.json' for stem in
                    ('dev-compact','fresh-native','fresh-compact') for arm in s.panel.ARMS
                    for part in (0,1)]
        if not any(path.exists() for path in expected):
            self.skipTest('only development native receipts archived')
        result = s.report()
        self.assertEqual(result['batches'],24)
        self.assertEqual(result['panels']['dev']['native'],self.provisional()['panels']['dev']['native'])
        for tag,size in [('dev',24),('fresh',18)]:
            data = result['panels'][tag]
            for arm in s.panel.ARMS:
                a,b = (data[f]['arms'][arm]['total'] for f in ('native','compact'))
                for row in (a,b):
                    self.assertEqual(sum(row[k] for k in ('supported','declined','invalid','denied',
                                                         'capped','wrong_in_scope')),size)
                pair = data['compact_vs_native'][arm]
                self.assertEqual(b['supported']-a['supported'],len(pair['gains'])-len(pair['losses']))


if __name__=='__main__':
    unittest.main()
