from pathlib import Path
import hashlib
import json
import struct
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/compile'))
from audit_bundle import (inspect_disassembly, inspect_tool_package,
                          CLRX_REPOSITORY, CLRX_REVISION, CLRX_SOURCE_SRI)


def line(offset, words, mnemonic):
    return f'/*{offset:012x}: {" ".join(f"{w:08x}" for w in words)} */ {mnemonic}'


class DirectIsaAuditTests(unittest.TestCase):
    def test_complete_words_and_entry_boundaries(self):
        words = [0xbf810000, 0xd8fe0000, 0x00000000]
        raw = struct.pack('<III', *words)
        text = '\n'.join([line(0, words[:1], 's_endpgm'), line(4, words[1:], 'ds_read_b96 v[0:2], v0')])
        result = inspect_disassembly(text, raw, [0, 4])
        self.assertEqual(result['covered_bytes'], 12)
        self.assertEqual(result['instruction_count'], 2)
        self.assertFalse(result['instruction_policy_pass'])
        with self.assertRaisesRegex(ValueError, 'kernel entry'):
            inspect_disassembly(text, raw, [8])

    def test_every_forbidden_family_is_reported(self):
        raw = bytes(4)
        for mnemonic in ['flat_load_dword', 'flat_store_dword', 'ds_read_b96',
                         'ds_write_b96', 'ds_read_b128', 'ds_write_b128',
                         'scratch_load_dword', 'scratch_store_dword']:
            result = inspect_disassembly(line(0, [0], mnemonic), raw, [0])
            self.assertFalse(result['instruction_policy_pass'])
            self.assertEqual(result['forbidden_instructions'][0]['mnemonic'], mnemonic)

    def test_gap_overlap_changed_truncated_and_empty_are_rejected(self):
        raw = bytes(8)
        cases = [line(4, [0], 's_endpgm'),
                 line(0, [0], 's_endpgm') + '\n' + line(0, [0], 's_endpgm'),
                 line(0, [1, 0], 's_endpgm'), line(0, [0], 's_endpgm'), '']
        for text in cases:
            with self.assertRaises(ValueError):
                inspect_disassembly(text, raw, [0])

    def test_unknown_data_and_extra_directives_are_rejected(self):
        for text in ['.int 0xffffffff', '.include "other.s"', '.gpu Tahiti',
                     line(0, [0], 's_endpgm') + '\n.int 0']:
            with self.assertRaises(ValueError):
                inspect_disassembly(text, bytes(4), [0])

    def package(self):
        prefix = Path('/nix/store/' + '0'*32 + '-clrx-review-fixture')
        files = {prefix/'bin/clrxasm': b'assembler fixture',
                 prefix/'bin/clrxdisasm': b'disassembler fixture'}
        metadata = {'repository': CLRX_REPOSITORY, 'revision': CLRX_REVISION,
                    'source_sri': CLRX_SOURCE_SRI, 'compiler_version': '21.1.8'}
        files[prefix/'share/clrx/source.json'] = json.dumps(metadata).encode()
        files[prefix/'share/clrx/SHA256SUMS'] = ''.join(
            hashlib.sha256(files[prefix/name]).hexdigest() + '  ' + name + '\n'
            for name in ('bin/clrxasm', 'bin/clrxdisasm')).encode()
        return prefix, files

    def test_pinned_package_checks_both_final_binary_hashes(self):
        prefix, files = self.package()
        with patch.object(Path, 'read_bytes', lambda path: files[path]):
            result = inspect_tool_package(prefix/'bin/clrxdisasm', prefix/'bin/clrxasm')
        self.assertTrue(result['tool_manifest_verified'])
        self.assertTrue(result['declared_source_matches_pin'])
        files[prefix/'bin/clrxasm'] += b'changed after fixup'
        with patch.object(Path, 'read_bytes', lambda path: files[path]):
            with self.assertRaisesRegex(ValueError, 'post-fixup checksum'):
                inspect_tool_package(prefix/'bin/clrxdisasm', prefix/'bin/clrxasm')

    def test_package_source_pin_and_checksum_table_are_strict(self):
        for kind in ('wrong-pin', 'duplicate', 'missing', 'extra'):
            prefix, files = self.package()
            if kind == 'wrong-pin':
                m = json.loads(files[prefix/'share/clrx/source.json'])
                m['revision'] = '0'*40
                files[prefix/'share/clrx/source.json'] = json.dumps(m).encode()
            elif kind == 'duplicate':
                files[prefix/'share/clrx/SHA256SUMS'] *= 2
            elif kind == 'missing':
                files[prefix/'share/clrx/SHA256SUMS'] = files[prefix/'share/clrx/SHA256SUMS'].splitlines()[0] + b'\n'
            else:
                files[prefix/'share/clrx/SHA256SUMS'] += b'0'*64 + b'  ../other\n'
            with patch.object(Path, 'read_bytes', lambda path: files[path]):
                with self.assertRaises(ValueError):
                    inspect_tool_package(prefix/'bin/clrxdisasm', prefix/'bin/clrxasm')

    def test_manual_tools_never_gain_packaged_manifest_verification(self):
        self.assertFalse(inspect_tool_package(Path('/tmp/manual/bin/clrxdisasm'),
                                             Path('/tmp/manual/bin/clrxasm'))['tool_manifest_verified'])
        self.assertFalse(inspect_tool_package(Path('/tmp/a/bin/clrxdisasm'),
                                             Path('/tmp/b/bin/clrxasm'))['tool_manifest_verified'])


if __name__ == '__main__':
    unittest.main()
