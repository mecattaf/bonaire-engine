# SPDX-License-Identifier: GPL-3.0-only
"""Offline synthetic preview receipts. No binaries, prompts, device or credentials required."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from qualification.pups_check import check, layer
from qualification.pups_probe import observe


def read_rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def encode(rows):
    return ''.join(json.dumps(row) + '\n' for row in rows)


def fixture(stage):
    # Adapt published Strix records to simulate the precise preview stdout format.
    if stage in check.STORAGE:
        row = next(r for r in read_rows(check.NATIVE.parent / 'storage/bench.jsonl')
                   if r['kind'] == stage and r['role'] == 'implement' and r['depth'] == 1
                   and r['mode'] == 'random' and r['backend'] == 'posix')
        for k in ('role', 'phase', 'synthetic_lease'):
            row.pop(k)
        row.update(nfs=dict(profile='nfs-root', mount_id=27, rsize=4096, **row.pop('nfs_mount')),
                   close_ns=3285)
        return [row]
    header, result = read_rows(check.NATIVE / 'final-local.jsonl')[:2]
    header.update(scope='attended, unqualified', softirq_cpu=5)
    if stage == 'one':
        result.update(positions=1, top5=[4211, 1822, 6093, 11290, 696],
                      logits=[15.452563, 13.49055, 13.128324, 12.877264, 12.451505],
                      expert_bytes_total=272220160, engram_bytes_total=65536,
                      unique_total=320, input_reads=1)
    if stage == '443':
        result.update(positions=443,input_reads=174,unique_total=25913,hits_total=18224,
                      expert_bytes_total=6540940032,engram_bytes_total=19378176,
                      top5=[248058,760,40,9764,2380],
                      logits=[22.44838,14.653084,14.432283,14.320923,14.073421])
    return [header, result]


BOOT = 'eeeeeeee-ffff-0000-1111-222222222222'


def probe_rows():
    counts = dict.fromkeys(check.OBS_COUNTS.split(), 0)
    counts['oom_kill'] = 1  # historical baseline only
    cpus = {0: dict(irq_count=0, net_rx=0, processed=0, dropped=0, time_squeeze=0, ticks=1,
                    softirq_ticks=0)}
    data = dict(boot_id=BOOT, interface='eth0', irq=23, nfs_mount_id=19,
                nfs_rsize=4096, mem_available_kib=6000000, collection_ns=500)
    for name in data.keys() | {'monotonic_ns'}:
        counts.pop(name, None)
    a = ('same', dict(data, monotonic_ns=10**9), counts, cpus)
    b = ('same', dict(data, monotonic_ns=2*10**9), counts, cpus)
    return [observe.report(0, None, a), observe.report(1, a, b)]


class ReceiptTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.write('status', '0\n')
        self.write('stderr', '')
        self.write('boot_id', BOOT + '\n')
        self.hashes = {name: h for h, name in (line.split() for line in
                       (check.NATIVE / 'SHA256SUMS').read_text().splitlines())}

    def write(self, name, value):
        (self.folder / name).write_text(value)

    def verify(self, stage, rows, intervals=None):
        self.write('stdout.jsonl', rows if isinstance(rows, str) else encode(rows))
        with patch.object(check, 'release', return_value=self.hashes):
            return check.review(stage, self.folder, self.folder, intervals)

    def test_release_verifier_no_untrusted_manifest(self):
        for name, value in check.MANIFESTS.items():
            self.assertEqual(check.digest(check.NATIVE / name), value)
            (self.folder / name).write_bytes((check.NATIVE / name).read_bytes())
        self.write('pups-trial', 'tampered')
        with self.assertRaisesRegex(ValueError, 'artifact mismatch'):
            check.release(self.folder)
        self.write('SHA256SUMS', 'replacement')
        with self.assertRaisesRegex(ValueError, 'wrong preview'):
            check.release(self.folder)

    def test_four_profiles(self):
        for stage in ['pages', 'bank', 'one', 'coding']:
            result = self.verify(stage, fixture(stage))
            self.assertTrue(result['preview_match'])
            self.assertEqual(result['observer'], 'absent')
            for key in ['console_qualified', 'inference_supported', 'admission_checked']:
                self.assertIs(result[key], False)

    def test_layer_distinct_release(self):
        manifest = layer.DIRECTORY/'SHA256SUMS'
        self.assertEqual(check.digest(manifest),layer.MANIFEST)
        self.write('SHA256SUMS',manifest.read_text())
        self.write('pups-layer-trial','wrong binary')
        with self.assertRaisesRegex(ValueError,'artifact mismatch'):
            layer.release(self.folder)
        self.write('SHA256SUMS',(check.NATIVE/'SHA256SUMS').read_text())
        with self.assertRaisesRegex(ValueError,'wrong layer preview'):
            layer.release(self.folder)

    def layer_observer(self):
        script = 'qualification/pups_probe/observe.py'
        self.write('observer.sha256',check.digest(check.BASE.parent/script)+'  '+script+'\n')
        self.write('observer.status','0\n')
        self.write('observer.stderr','')
        rows = probe_rows()
        rows[1].update(monotonic_ns=101*10**9,elapsed_ns=100*10**9)
        self.write('observer.jsonl',encode(rows))

    def test_layer_must_match_profile_and_stamps(self):
        self.layer_observer()
        hashes = {k:v for v,k in (l.split() for l in (layer.DIRECTORY/'SHA256SUMS').read_text().splitlines())}
        with patch.object(layer,'release',return_value=hashes):
            for stage in ('one','coding','443'):
                header,row = fixture(stage)
                header.update(scope=layer.SCOPE)
                with self.assertRaises(ValueError):
                    self.verify('coding' if stage=='443' else stage,[header,row])
                def verify():
                    return layer.review(stage,self.folder,self.folder,1)
                with self.assertRaises((ValueError,OSError)):
                    verify()
                begin = dict(boot_id=BOOT,stage='layer-'+stage,monotonic_ns=10**9)
                self.write('begin.jsonl',encode([begin]))
                self.write('end.jsonl',encode([dict(begin,monotonic_ns=101*10**9-500)]))
                self.assertTrue(verify()['layer_preview_match'])
                for bad in [dict(header,scope='attended, unqualified'),dict(header,slots=511)]:
                    self.write('stdout.jsonl',encode([bad,row]))
                    with self.assertRaises(ValueError):
                        verify()
                self.write('stdout.jsonl',encode([header,dict(row,hits_total=row['hits_total']+1)]))
                with self.assertRaises(ValueError):
                    verify()

    def test_group_manifest_and_explicit_flag(self):
        group = layer.GROUP_DIRECTORY/'SHA256SUMS'
        self.assertEqual(check.digest(group),layer.GROUP_MANIFEST)
        self.write('SHA256SUMS',group.read_text())
        self.write('pups-group-trial','wrong binary')
        with self.assertRaisesRegex(ValueError,'artifact mismatch'):
            layer.release(self.folder,group=True)
        with self.assertRaisesRegex(ValueError,'wrong layer preview'):
            layer.release(self.folder)
        self.write('SHA256SUMS',(layer.DIRECTORY/'SHA256SUMS').read_text())
        with self.assertRaisesRegex(ValueError,'wrong group preview'):
            layer.release(self.folder,group=True)
        with self.assertRaisesRegex(ValueError,'mutually exclusive'):
            layer.review('443',self.folder,self.folder,1,self.folder,group=True)
        args = ['443',str(self.folder),'--trials',str(self.folder),'--intervals','1']
        for flags in [['--group','--control-trials',str(self.folder)],['--gro']]:
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as exc:
                layer.main(args+flags)
            self.assertEqual(exc.exception.code,2)
        self.write('status','40\n')
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(layer.main(args+['--group']),40)
            self.assertEqual(out.getvalue(),'')

    def test_group_match_stamps_and_distinct_counters(self):
        self.layer_observer()
        hashes = {k:v for v,k in (l.split() for l in
                  (layer.GROUP_DIRECTORY/'SHA256SUMS').read_text().splitlines())}
        for stage in ('one','coding','443'):
            ref = json.loads((layer.GROUP_DIRECTORY.parent/f'fixed-group-{stage}.json').read_bytes())
            header,row = fixture(stage)
            header.update(scope='attended grouped prefill, unqualified',slots=ref['slots'])
            if stage=='443':
                row.update(unique_total=7689,hits_total=0)
            self.write('stdout.jsonl',encode([header,row]))
            begin = dict(boot_id=BOOT,stage='group-'+stage,monotonic_ns=10**9)
            self.write('begin.jsonl',encode([begin]))
            self.write('end.jsonl',encode([dict(begin,monotonic_ns=101*10**9-500)]))
            args = [stage,str(self.folder),'--trials',str(self.folder),'--intervals','1','--group']
            with patch.object(layer,'release',return_value=hashes) as release:
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(layer.main(args),0)
                result = json.loads(out.getvalue())
                release.assert_called_once_with(self.folder,group=True)
                self.assertEqual(result['stage'],'group-'+stage)
                self.assertTrue(result['group_preview_match'])
                for key in ('layer_preview_match','control_replay_match','admission_checked',
                            'console_qualified','inference_supported'):
                    self.assertIs(result[key],False)
                self.assertEqual(result['binary_sha256'],ref['binaries']['pups-group-trial'])
                self.assertEqual(result['input_sha256'],ref['input_sha256'])
                self.assertEqual(result['derived_group_width'],7 if stage=='443' else 1)
                self.assertEqual(result['derived_reserve_bytes'],ref['reserve'])
                self.assertEqual(result['expert_bytes'],850688*ref['prefill_fills'])
                for bad in [dict(header,scope=layer.SCOPE),dict(header,slots=511),
                            dict(header,scope='attended, unqualified')]:
                    self.write('stdout.jsonl',encode([bad,row]))
                    with self.assertRaises(ValueError):
                        layer.review(stage,self.folder,self.folder,1,group=True)
                if stage=='443':
                    # The old layer schedule has the same payload and logits.
                    wrong = dict(row,unique_total=25913,hits_total=18224)
                    self.write('stdout.jsonl',encode([header,wrong]))
                    with self.assertRaises(ValueError):
                        layer.review(stage,self.folder,self.folder,1,group=True)
                self.write('stdout.jsonl',encode([header,row]))
                self.write('begin.jsonl',encode([dict(begin,stage='layer-'+stage)]))
                with self.assertRaises(ValueError):
                    layer.review(stage,self.folder,self.folder,1,group=True)
                self.write('begin.jsonl',encode([begin]))
                self.write('end.jsonl',encode([dict(begin,monotonic_ns=101*10**9)]))
                with self.assertRaisesRegex(ValueError,'does not bracket'):
                    layer.review(stage,self.folder,self.folder,1,group=True)

    def test_control_replay_and_original_scope(self):
        manifest = (layer.DIRECTORY/'SHA256SUMS').read_text()
        hashes = {k:v for v,k in (l.split() for l in manifest.splitlines())}
        key=hashes['443.u32']
        original=json.loads((layer.DIRECTORY.parent/'control443.json').read_bytes())
        replay=json.loads((layer.DIRECTORY.parent/'baseline443.json').read_bytes())
        self.assertEqual(original['replay_sha256'],layer.REPLAY)
        self.assertFalse(original['console_qualified'] or replay['console_qualified'])
        self.assertEqual(original['guarded_sha256'],self.hashes['pups-trial'])
        self.assertEqual(original['ranks_prefix_sha256'],replay['ranks_prefix_sha256'])
        self.assertEqual(len(replay['hits']),4096-256+1)
        metadata=json.loads((layer.DIRECTORY.parent/'metadata443.json').read_bytes())
        self.assertFalse(metadata['console_qualified'])
        self.assertEqual(metadata['replay_sha256'],layer.REPLAY)
        self.assertEqual(metadata['input_rank_sha256'],original['ranks_prefix_sha256'])
        self.assertEqual((metadata['comparisons'],metadata['differences']),(3841,0))
        lines=''.join(f'{n} {h}\n' for n,h in enumerate(replay['hits'],256))
        self.assertEqual(hashlib.sha256(lines.encode()).hexdigest(),metadata['counts_sha256'])
        for sample in original['results']:
            self.assertEqual(sample['hits'],layer.control_hits(sample['slots'],key))
            self.assertEqual(sample['expert_bytes'],850688*(25913-sample['hits']))
        for slots,hits in [(256,1483),(2048,9392),(2618,11354),(2701,11601)]:
            self.assertEqual(layer.control_hits(slots,key),hits)
        for slots in [255,4097,True,256.0,None]:
            with self.assertRaises(ValueError):
                layer.control_hits(slots,key)
        with self.assertRaises(ValueError):
            layer.control_hits(2048,hashes['one.u32'])
        header,row=fixture('coding')
        header.update(slots=2048)
        n,count,size,reads,ids,logits=layer.CASES['443']
        row.update(positions=n,input_reads=reads,unique_total=count,hits_total=9392,
                   expert_bytes_total=14054216448,engram_bytes_total=size,top5=ids,logits=logits)
        self.write('stdout.jsonl',encode([header,row]))
        self.layer_observer()
        begin=dict(boot_id=BOOT,stage='control-443',monotonic_ns=10**9)
        self.write('begin.jsonl',encode([begin]))
        self.write('end.jsonl',encode([dict(begin,monotonic_ns=101*10**9-500)]))
        with patch.object(layer,'release',return_value=hashes), \
                patch.object(check,'release',return_value=self.hashes):
            def verify():
                return layer.review('443',self.folder,self.folder,1,self.folder)
            result=verify()
            self.assertTrue(result['control_replay_match'])
            self.assertFalse(result['layer_preview_match'])
            self.assertEqual(result['binary_sha256'],self.hashes['pups-trial'])
            for bad in [dict(header,slots=2618),dict(header,scope=layer.SCOPE)]:
                self.write('stdout.jsonl',encode([bad,row]))
                with self.assertRaises(ValueError):
                    verify()
            self.write('stdout.jsonl',encode([header,row]))
            self.write('begin.jsonl',encode([dict(begin,stage='layer-443')]))
            with self.assertRaises(ValueError):
                verify()

    def test_counter_window_excludes_absolute_baseline_and_outside_samples(self):
        a,b=probe_rows()
        rows=[dict(a,nfs_server_read_bytes=1000000)]
        for i in range(1,6):
            rows.append(dict(b,monotonic_ns=(1+i)*10**9,nfs_server_read_bytes=10*i))
        # End falls during sample 3. Include sample 4 to bracket the end.
        w=layer.window(rows,[2*10**9,4*10**9-100])
        self.assertEqual((w['first_interval'],w['last_interval'],w['nfs_server_read_bytes']),(2,4,90))
        self.assertEqual(w['leading_ns']+w['trial_ns']+w['trailing_ns'],w['elapsed_ns'])
        w=layer.window(rows,[10**9,2*10**9-500])
        self.assertEqual(w['nfs_server_read_bytes'],10)

    def test_model_and_storage_rejections_preserve_status(self):
        model = json.loads((check.NATIVE / 'negative.json').read_text())
        storage = json.loads((check.NATIVE.parent / 'storage/checks.json').read_text())
        codes = [item['exit'] for item in model.values()]
        codes.extend(storage['rejection_exit_codes'].values())
        for code in codes:
            self.write('status', str(code)+'\n')
            with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()) as out:
                argv = ['one', str(self.folder), '--trials', str(self.folder)]
                self.assertEqual(check.main(argv), code)
                self.assertEqual(out.getvalue(), '')

    def test_malformed_streams_and_missing_fields(self):
        text = encode(fixture('pages'))
        for data in ['', text[:-1], text + text, text.replace('{', '{"kind":"pages",', 1),
                     text.replace('"depth": 1', '"depth": true'), text.replace('4096', '1e500'),
                     '[]\n', text+'\n']:
            with self.assertRaises(ValueError):
                self.verify('pages', data)
        for file, value in [('status', '0'), ('status', '0\n40\n'), ('status', '-1\n'),
                            ('stderr', 'stopped: test\n'), ('boot_id', 'absent\n')]:
            old = (self.folder / file).read_text()
            self.write(file, value)
            with self.assertRaises(ValueError):
                self.verify('one', fixture('one'))
            self.write(file, old)

    def test_storage_manifest_and_accounting(self):
        for key, value in [('backend', 'aio'), ('mode', 'normal'), ('verified_records', 1341),
                           ('logical_bytes', 0), ('submitted_bytes', 1145053184), ('requests', 764),
                           ('batches', 765), ('synthetic_lease', False), ('console_qualified', 0),
                           ('trace_sha256', self.hashes['implement.pages']), ('elapsed_ns', 1)]:
            row, = fixture('bank')
            row[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.verify('bank', [row])
        for key, value in [('mount_id', 0), ('rsize', 1 << 21), ('profile', 'nfs-model'),
                           ('server_read_bytes', -1)]:
            row, = fixture('pages')
            row['nfs'][key] = value
            with self.assertRaises(ValueError):
                self.verify('pages', [row])

    def test_reject_lab_and_wrong_predictions(self):
        with self.assertRaises(ValueError):
            self.verify('coding', read_rows(check.NATIVE / 'final-local.jsonl')[:2])
        for key, value in [('scope', 'Strix lab, synthetic telemetry'), ('policy', 1), ('chunk', 32),
                           ('softirq_cpu', 27), ('slots', 4097), ('positions', 55), ('hits_total', 1),
                           ('direct', 0), ('input_reads', 18), ('expert_bytes_total', 0),
                           ('logits', [float('nan')]*5), ('logits', [1]*5),
                           ('top5', [318, 292, 65, 220, 2153])]:
            rows = fixture('coding')
            rows[0 if key in rows[0] else 1][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.verify('coding', rows)

    def test_window_required_and_enforced(self):
        script = 'qualification/pups_probe/observe.py'
        self.write('observer.sha256', check.digest(check.BASE.parent / script)+'  '+script+'\n')
        self.write('observer.status','0\n')
        self.write('observer.stderr','')
        rows = probe_rows()
        rows[1].update(monotonic_ns=101*10**9,elapsed_ns=100*10**9)
        self.write('observer.jsonl',encode(rows))
        for stage in ('pages','bank','one','coding'):
            self.write('stdout.jsonl',encode(fixture(stage)))
            with patch.object(check,'release',return_value=self.hashes):
                def verify():
                    return check.review(stage,self.folder,self.folder,1,require_coverage=True)
                with self.assertRaises((OSError,ValueError)):
                    verify()
                begin = dict(boot_id=BOOT,stage=stage,monotonic_ns=10**9)
                end = dict(begin,monotonic_ns=101*10**9-500)
                self.write('begin.jsonl',encode([begin]))
                self.write('end.jsonl',encode([end]))
                self.assertIn('brackets',verify()['observer'])
                for bad in [dict(end,monotonic_ns=101*10**9-499),
                            dict(end,monotonic_ns=10**9+1),dict(end,monotonic_ns=0),
                            dict(end,monotonic_ns=True),dict(end,stage='invalid'),
                            dict(end,boot_id='00000000-ffff-0000-1111-222222222222')]:
                    self.write('end.jsonl',encode([bad]))
                    with self.assertRaises(ValueError):
                        verify()
                self.write('end.jsonl',encode([end]))
                self.write('begin.jsonl',encode([dict(begin,monotonic_ns=10**9-1)]))
                with self.assertRaisesRegex(ValueError,'does not bracket'):
                    verify()

    def test_observer_correlation(self):
        with self.assertRaises(OSError):
            self.verify('bank', fixture('bank'), intervals=1)
        script = 'qualification/pups_probe/observe.py'
        self.write('observer.sha256', check.digest(check.BASE.parent / script)+'  '+script+'\n')
        self.write('observer.status', '0\n')
        self.write('observer.stderr', '')
        self.write('observer.jsonl', encode(probe_rows()))
        self.assertIn('same boot', self.verify('bank', fixture('bank'), intervals=1)['observer'])
        with self.assertRaises(ValueError):
            self.verify('bank', fixture('bank'))  # default expects 30 intervals
        for key, value in [('boot_id', 'ffffffff-ffff-0000-1111-222222222222'), ('seq', 2),
                           ('nfs_rsize', 8192), ('nfs_mount_id', 27), ('pswpout', 1), ('oom_kill', 1),
                           ('nfs_read_errors', 1), ('elapsed_ns', 2)]:
            rows = probe_rows()
            rows[1][key] = value
            self.write('observer.jsonl', encode(rows))
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.verify('bank', fixture('bank'), intervals=1)
        self.write('observer.status', '40\n')
        with self.assertRaises(check.FailedStatus):
            self.verify('bank', fixture('bank'), intervals=1)
