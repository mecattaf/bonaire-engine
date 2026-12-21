# SPDX-License-Identifier: GPL-3.0-only
"""Validate the archived lossless compression experiment without model files."""
import json
import unittest

from references import loyal_packsize as probe


EV = probe.lx.EV
STUDY = json.loads((EV/'packsize/study.json').read_text())
BLOCKS = json.loads((EV/'packsize/blocks.json').read_text())


class PackSizeTest(unittest.TestCase):
    def test_roundtrip_rejects_bad_decode(self):
        class Damaged:
            @staticmethod
            def compress(frame,level):
                return b'short'

            @staticmethod
            def decompress(data):
                return b'wrong'

        with self.assertRaisesRegex(ValueError,'non-identical'):
            probe.measure([bytes(4096)],4096,3,Damaged)

    def test_byte_savings_do_not_imply_page_savings(self):
        class Smaller:
            @staticmethod
            def compress(frame,level):
                return frame[:4000]

            @staticmethod
            def decompress(data):
                return bytes(4096)

        stats = probe.measure([bytes(4096)],4096,15,Smaller)
        self.assertEqual(stats['bytes_zstd'],4000)
        self.assertEqual(stats['bytes_aligned_with_fallback'],4096)

    def test_cold_deduplication_resets_per_batch(self):
        replay = probe.cold([[0,1,1,31,32],[31]])
        self.assertEqual((replay['pages'],replay['blocks']),(5,3))
        self.assertEqual((replay['distinct_pages'],replay['distinct_blocks']),(4,2))
        self.assertIsNone(probe.cold([])['tie_ratio'])

    def test_native_trace_replay_and_weighted_blocks(self):
        groups = probe.role_groups()
        all_groups = [g for role in groups.values() for phase in role.values() for g in phase]
        total = probe.cold(all_groups)
        self.assertEqual(total,STUDY['replay']['all'])
        self.assertEqual(total['blocks'],BLOCKS['cold_blocks'])
        self.assertEqual(total['distinct_blocks'],BLOCKS['unique_blocks'])
        self.assertEqual(BLOCKS['blocks_per_role_cache'],
                         sum(r['distinct_blocks'] for r in STUDY['replay']['by_role'].values()))
        self.assertEqual(total['bytes_4k'],46637056)
        for level,data in BLOCKS['levels'].items():
            self.assertLessEqual(data['raw_fallback_bytes'],data['zstd_bytes'])
            self.assertLessEqual(data['raw_fallback_bytes'],data['aligned_bytes'])
            self.assertLessEqual(data['aligned_bytes'],total['bytes_128k'])
            self.assertEqual(data['aligned_bytes']%4096,0)
            self.assertEqual(STUDY['samples']['actual_requests']['tests']['4096-'+level]['bytes_in'],
                             total['bytes_4k'])

    def test_strata_and_reweighting(self):
        samples = STUDY['samples']
        for name,size in [('qwen_bf16',8),('published_trits',32),('published_scales',16),('prepared',16)]:
            for tag,item in samples[name]['tests'].items():
                width = int(tag.split('-')[0])
                self.assertEqual(item['frames']*width,size*(1<<20))
                self.assertEqual(item['bytes_in'],item['frames']*width)
                self.assertLessEqual(item['smaller_frames'],item['frames'])
                self.assertLessEqual(item['bytes_with_raw_fallback'],item['bytes_in'])
        for key,ratio in STUDY['weighted_published_ratio'].items():
            a = samples['published_trits']['tests'][key]
            b = samples['published_scales']['tests'][key]
            self.assertEqual(ratio,probe.weighted(a,b))
