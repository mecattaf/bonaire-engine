"""Storage workload, donor comparisons and Strix evidence, without model files."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from engines.loyal.engram import GROUP, PAGES, ROWS, SHARDS
from engines.loyal.plan import SLOT
from engines.loyal.storage.donors import aligned_bytes, compare, runs
from engines.loyal.storage.pages import COUNT, PAGE, TABLE_SHA256, prepare
from engines.loyal.storage.workload import BATCH, ROLES, expert_batches, page_batches, write_batches

HERE = Path(__file__).resolve().parents[1] / 'qualification/evidence/2026-12-21/loyal'
EVIDENCE = HERE / 'storage'


class StorageTest(unittest.TestCase):
    def test_exact_alignment_and_bounded_runs(self):
        self.assertEqual(aligned_bytes(0), 208*4096)
        self.assertEqual(aligned_bytes(10239), 208*4096)
        for i in range(10240):
            size = aligned_bytes(i)
            start = i * SLOT // 4096 * 4096
            self.assertIn(size, (208*4096, 209*4096))
            self.assertLess(start + size - 4096, (i+1)*SLOT)
            self.assertGreaterEqual(start + size, (i+1)*SLOT)
            self.assertLessEqual(start + size, 10240*SLOT)
        self.assertEqual(runs([]), 0)
        self.assertEqual(runs([2, 1, 3, 0, 4]), 2)
        self.assertEqual(runs([254, 255, 256, 257]), 2)
        self.assertEqual(runs([0, 2, 3, 5]), 3)

    def test_pages_reset_at_shards(self):
        ids = [0, GROUP-1, GROUP, ROWS-1, ROWS, SHARDS*ROWS-1] + [1]*10
        expected = [0, 1, PAGES-1, PAGES, COUNT-1]
        self.assertEqual(page_batches([ids, ids]), [(0, expected), (1, expected)])
        for bad in ([-1]*16, [SHARDS*ROWS]*16, [1]*15):
            with self.assertRaises(ValueError):
                page_batches([bad])
        batches = page_batches([[i*GROUP for i in range(16)]])
        self.assertEqual(batches, [(0, list(range(8))), (0, list(range(8, 16)))])

    def test_page_authentication_requires_whole_file(self):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name)
            (path / 'engram.bin').write_bytes(bytes(PAGE))
            with self.assertRaises(ValueError):
                prepare(path)
            self.assertFalse((path / 'pages.sha256').exists())
        table = json.loads((EVIDENCE / 'page-table.json').read_text())
        self.assertEqual(table['table_sha256'], TABLE_SHA256)
        self.assertEqual(table['table_bytes'], COUNT*32)

    def test_expert_trace_reproduces_receipt(self):
        def read(name):
            return [json.loads(row) for row in (HERE / 'roles' / f'{name}.jsonl').read_text().splitlines()]

        receipt = json.loads((EVIDENCE / 'workload.json').read_text())
        prefix = read('prefix')
        with tempfile.TemporaryDirectory() as name:
            for role in ROLES:
                rows = read(role)
                trace = expert_batches(prefix + rows[:-48], rows[-48:], receipt['expert_slots'])
                path = Path(name) / role
                actual = write_batches(path, trace, SLOT)
                self.assertEqual(json.loads(json.dumps(actual)), receipt['roles'][role]['bank'])
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), actual['trace_sha256'])
                for pos, n, *ids in BATCH.iter_unpack(path.read_bytes()):
                    self.assertLess(pos, 48)
                    self.assertTrue(1 <= n <= 8)
                    self.assertEqual(len(set(ids[:n])), n)
                    self.assertEqual(len({i//256 for i in ids[:n]}), 1)
                    self.assertFalse(any(ids[n:]))

    def test_donor_bounds(self):
        study = compare(HERE / 'roles')
        self.assertEqual(study, json.loads((EVIDENCE / 'donor-study.json').read_text()))
        for result in study['roles'].values():
            chunks = result['ideal_direct_chunks']
            self.assertEqual(chunks['1048576'], result['decode_misses'])
            self.assertEqual(chunks['4096'] * 4096, result['direct_bytes'])
            self.assertLess(chunks['65536'], chunks['4096'])

    def test_crossover_integrity_and_scope(self):
        tasks = json.loads((EVIDENCE / 'workload.json').read_text())['roles']['implement']
        direct = json.loads((EVIDENCE / 'donor-study.json').read_text())['roles']['implement']
        for name, third in (('direct', 'uring'), ('overlap', 'aio-overlap')):
            with self.subTest(study=name):
                lines = (EVIDENCE / f'{name}-crossover.jsonl').read_text().splitlines()
                runs = [json.loads(line) for line in lines]
                expected = []
                for kind in ('pages', 'bank'):
                    for depth, rotation in ((1, 0), (2, 1), (4, 0), (4, 1), (4, 2)):
                        if name == 'overlap' and depth != 4:
                            continue
                        order = ('posix', 'aio', third)
                        for backend in order[rotation:] + order[:rotation]:
                            expected.append((kind, depth, f'rotation-{rotation}', backend))
                sequence = [(r['kind'], r['depth'], r['phase'], r['backend']) for r in runs]
                self.assertEqual(sequence, expected)
                for r in runs:
                    task = tasks[r['kind']]
                    self.assertTrue(r['synthetic_lease'])
                    self.assertFalse(r['console_qualified'] or r['inference_supported'])
                    self.assertEqual((r['role'], r['mode']), ('implement', 'direct'))
                    self.assertEqual(r['trace_sha256'], task['trace_sha256'])
                    self.assertEqual(r['verified_records'], task['records'])
                    self.assertEqual(r['logical_bytes'], task['logical_bytes'])
                    self.assertEqual(r['submitted_bytes'], direct['direct_bytes']
                                     if r['kind'] == 'bank' else task['logical_bytes'])
                    self.assertGreaterEqual(r['elapsed_ns'], r['fetch_ns'] + r['verify_copy_ns'])
                    self.assertGreater(r['close_ns'], 0)
                    self.assertEqual(r['nfs_mount']['read_ops'], r['verified_records'])
                    self.assertEqual(r['nfs_mount']['server_read_bytes'], r['submitted_bytes'])

    def test_aio_gates(self):
        checks = json.loads((EVIDENCE / 'checks.json').read_text())
        self.assertFalse(checks['console_qualified'])
        rejected = checks['rejection_exit_codes']
        self.assertEqual(rejected['aio_missing_lease'], 40)
        self.assertEqual(rejected['aio_invalid_buffered'], 2)
        for kind in ('bank', 'pages'):
            for engine in ('aio', 'aio-overlap'):
                self.assertEqual(rejected[f'{kind}_{engine}_digest_mismatch'], 6)

    def test_bench_scope_and_packet_checks(self):
        inputs = json.loads((EVIDENCE / 'workload.json').read_text())['roles']
        donors = json.loads((EVIDENCE / 'donor-study.json').read_text())['roles']
        packets = json.loads((EVIDENCE / 'records.json').read_text())['runs']
        lines = (EVIDENCE / 'bench.jsonl').read_text().splitlines()
        self.assertEqual(len(lines), 44)
        matrix = set()
        for row in map(json.loads, lines):
            role, kind = row['role'], row['kind']
            self.assertTrue(row['synthetic_lease'])
            self.assertFalse(row['console_qualified'] or row['inference_supported'])
            task = inputs[role][kind]
            self.assertEqual(row['verified_records'], task['records'])
            self.assertEqual(row['trace_sha256'], task['trace_sha256'])
            self.assertEqual(row['logical_bytes'], task['logical_bytes'])
            if role == 'implement':
                matrix.add((kind, row['backend'], row['mode'], row['depth']))
            if row['mode'] == 'direct' and kind == 'bank':
                self.assertEqual(row['submitted_bytes'], donors[role]['direct_bytes'])
            else:
                self.assertEqual(row['submitted_bytes'], row['logical_bytes'])
        self.assertEqual(len(matrix), 2*2*3*3)
        for role in ROLES:
            result = packets[role]
            self.assertEqual(result['id_mismatches'] + result['packet_mismatches'], 0)
            self.assertEqual(result['packet_bytes'], result['tokens']*512)
            single, _, _, cached = result['checks']
            self.assertEqual(single['decode_reads'], inputs[role]['pages']['records'])
            self.assertLessEqual(cached['decode_reads'], single['decode_reads'])
            self.assertTrue(cached['cached'])


if __name__ == '__main__':
    unittest.main()
