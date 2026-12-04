import importlib.util
import json
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools' / 'compile'))
from pkrn import Bundle, Elf, Kernel, CONTROL_SHA256, sha256, audit_assembly, verify_manifest


class KernelPackageTests(unittest.TestCase):
    def setUp(self):
        self.raw = (ROOT/'kernels/garlic-control/kernels.bin').read_bytes()

    def test_frozen_control(self):
        bundle = Bundle.parse(self.raw)
        self.assertEqual(sha256(self.raw), CONTROL_SHA256)
        self.assertEqual(len(bundle.kernels), 130)
        self.assertEqual(len(bundle.text), 411460)
        self.assertEqual(bundle.encode(), self.raw)
        self.assertTrue(all(k.user_sgprs == 6 and k.kernarg_sgpr == 4 for k in bundle.kernels))
        self.assertLessEqual(max(k.lds_bytes for k in bundle.kernels), 32768)

    def test_truncation_and_trailing_bytes(self):
        for raw in (self.raw[:11], self.raw[:-1], self.raw+b'\0'):
            with self.assertRaises(ValueError): Bundle.parse(raw)

    def test_abi_corruption(self):
        for off, value in ((44,1), (52,1), (56,8), (60,2)):
            data = bytearray(self.raw)
            struct.pack_into('<I',data,off,value)
            with self.assertRaises(ValueError): Bundle.parse(data)

    def test_no_silent_name_truncation(self):
        data = bytearray(self.raw)
        data[12:44] = b'x'*32
        with self.assertRaises(ValueError): Bundle.parse(data)

    def test_manifest_identity_and_records(self):
        b = Bundle.parse(self.raw)
        m = b.manifest(compiler={'identity':'upstream binary'})
        verify_manifest(b,m,require_abi=False)
        m['kernels'][0]['rsrc1'] ^= 1
        with self.assertRaises(ValueError): verify_manifest(b,m,require_abi=False)

    def test_runtime_manifest_requires_complete_abi(self):
        b=Bundle.parse(self.raw)
        with self.assertRaises(ValueError): verify_manifest(b,b.manifest(compiler={}))
        m=json.loads((ROOT/'kernels/garlic-control/manifest.json').read_text())
        verify_manifest(b,m)
        m['kernels'][0]['kernarg_schema'][0]['offset']=1
        with self.assertRaises(ValueError):verify_manifest(b,m)

    def test_instruction_scan(self):
        audit_assembly('; flat_load_dword comment\n // ds_read_b96 comment\n'
                       ' ds_read2_b64 v[0:3], v4\n ds_write_b64 v0, v[1:2]\n'
                       ' v_add_f32 v0, v1, v2\n')
        for op in ('flat_load_dword', 'ds_read_b96', 'ds_write_b96',
                   'ds_read_b128', 'ds_write_b128', 'scratch_load_dword'):
            with self.assertRaises(ValueError): audit_assembly('  '+op+' v0, v1')

    @staticmethod
    def synthetic_elf(*, entry=0, entry_size=4, descriptor_size=64, descriptor_count=1):
        """An inert ELF fixture: parser evidence only, never GPU instructions."""
        names = b'\0.shstrtab\0.text\0.rodata\0.strtab\0.symtab\0'
        strings = b'\0probe\0probe.kd\0'
        descriptor = bytearray(64)
        struct.pack_into('<III', descriptor, 0, 0, 0, 8)
        struct.pack_into('<IIH', descriptor, 48, 0, 6 << 1, 9)
        symbols = bytearray(24)
        symbols += struct.pack('<IBBHQQ', 1, 0x12, 0, 2, entry, entry_size)
        if descriptor_count:
            symbols += struct.pack('<IBBHQQ', 7, 0x11, 0, 3, 0, descriptor_size)
        contents = [b'', names, bytes(256), bytes(descriptor), strings, bytes(symbols)]
        data = bytearray(64 + 64 * len(contents))
        data[:6] = b'\x7fELF\x02\x01'
        struct.pack_into('<HH', data, 16, 1, 224)
        struct.pack_into('<Q', data, 40, 64)
        struct.pack_into('<I', data, 48, 0x26)
        struct.pack_into('<HHH', data, 58, 64, len(contents), 1)
        for i, content in enumerate(contents):
            name = names.find([b'', b'.shstrtab', b'.text', b'.rodata', b'.strtab', b'.symtab'][i])
            typ = 0 if i == 0 else 2 if i == 5 else 3 if i in (1, 4) else 1
            offset = len(data)
            data.extend(content)
            struct.pack_into('<IIQQQQIIQQ', data, 64 + 64 * i,
                             name, typ, 0, 0, offset, len(content), 4 if i == 5 else 0,
                             0, 1, 24 if i == 5 else 0)
        return bytes(data)

    def test_elf_symbol_extents_are_enforced(self):
        good = Elf(self.synthetic_elf())
        bundle, descriptors = good.export()
        self.assertEqual(len(bundle.kernels), 1)
        self.assertEqual(descriptors['probe']['entry_text_bytes'], 4)
        for overrides in ({'entry_size': 0}, {'entry_size': 257},
                          {'entry': 256}, {'descriptor_size': 0},
                          {'descriptor_size': 63}, {'descriptor_size': 65}):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                Elf(self.synthetic_elf(**overrides)).export()

    def test_elf_without_kernel_descriptor_cannot_pass(self):
        with self.assertRaisesRegex(ValueError, 'no AMDHSA kernels'):
            Elf(self.synthetic_elf(descriptor_count=0)).export()

    def test_malformed_elf(self):
        for data in (b'', b'\x7fELF\x02\x02'+bytes(58)):
            with self.assertRaises(ValueError): Elf(data)

    def test_rdna_object_cannot_be_exported_as_bonaire(self):
        # A minimal valid AMDGPU ELF64 section table isolates the architecture
        # check from unrelated descriptor parsing. gfx1151 is LLVM e_flags0x4a.
        elf=bytearray(129)
        elf[:6]=b'\x7fELF\x02\x01'
        struct.pack_into('<HH',elf,16,1,224)
        struct.pack_into('<Q',elf,40,64)
        struct.pack_into('<I',elf,48,0x4a)
        struct.pack_into('<HHH',elf,58,64,1,0)
        struct.pack_into('<IIQQQQIIQQ',elf,64,0,3,0,0,128,1,0,0,1,0)
        parsed=Elf(bytes(elf))
        with self.assertRaisesRegex(ValueError,'requires ELF gfx704'):
            parsed.export()


if __name__ == '__main__': unittest.main()
