"""Compiler-driver contract; native codegen evidence is recorded separately."""
import subprocess
import tempfile
import unittest
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools' / 'compile'))
import compile_bundle as compiler_tool
import test_kernel_package as kernel_fixtures


class CompilerPipelineTests(unittest.TestCase):
    ASSEMBLY = '''\t.text
probe:
 s_endpgm
\t.amdgpu_metadata
amdhsa.kernels:
  - .args:
      - .offset: 0
        .size: 8
        .value_kind: global_buffer
        .address_space: global
        .type_name: 'float*'
    .group_segment_fixed_size: 0
    .kernarg_segment_size: 8
    .name: probe
    .private_segment_fixed_size: 0
    .sgpr_spill_count: 0
    .vgpr_spill_count: 0
    .wavefront_size: 64
    .sgpr_count: 8
    .vgpr_count: 1
    .reqd_workgroup_size:
      - 64
      - 1
      - 1
'''

    def compile_fixture(self, root, *, emit_assembly=True, assembly=None):
        source = root / 'different-source-stem.cl'
        source.write_text('/* inert compiler-driver fixture, not a GPU experiment */\n')
        clang = root / 'clang'
        clang.write_bytes(b'compiler identity fixture')
        output = root / 'output'

        def fake_clang(command, **kwargs):
            if command == [str(clang), '--version']:
                return subprocess.CompletedProcess(command, 0, 'clang version 21.1.8\n', '')
            self.assertIn('-save-temps=obj', command)
            self.assertIn('-c', command)
            self.assertNotIn('-S', command)
            object_path = Path(command[command.index('-o') + 1])
            object_path.write_bytes(kernel_fixtures.KernelPackageTests.synthetic_elf())
            if emit_assembly:
                (object_path.parent / (source.stem + '.s')).write_text(assembly or self.ASSEMBLY)
            return subprocess.CompletedProcess(command, 0, '', 'recorded compiler output\n')

        with patch.object(compiler_tool.subprocess, 'run', side_effect=fake_clang) as run:
            result = compiler_tool.compile_bundle(source, output, clang=str(clang))
        return result, output, run.call_count

    def test_audited_assembly_and_object_share_one_compiler_pipeline(self):
        with tempfile.TemporaryDirectory(prefix='bnr-compiler-pipeline-') as name:
            result, output, calls = self.compile_fixture(Path(name))
            self.assertEqual(calls, 2)  # version query plus one compilation
            self.assertEqual(len(result['compiler']['commands']), 1)
            self.assertTrue(result['compiler']['assembly_object_same_pipeline'])
            self.assertTrue((output / 'kernels.s').is_file())
            self.assertFalse((output / 'different-source-stem.s').exists())
            self.assertEqual((output / 'kernels.s.log').read_text(), 'recorded compiler output\n')
            self.assertEqual((output / 'kernels.o.log').read_text(), 'recorded compiler output\n')

    def test_missing_same_pipeline_assembly_cannot_emit_a_bundle(self):
        with tempfile.TemporaryDirectory(prefix='bnr-compiler-missing-') as name:
            root = Path(name)
            with self.assertRaisesRegex(ValueError, 'omitted the assembly'):
                self.compile_fixture(root, emit_assembly=False)
            self.assertFalse((root / 'output/kernels.bin').exists())

    def test_forbidden_saved_instruction_cannot_emit_a_bundle(self):
        with tempfile.TemporaryDirectory(prefix='bnr-compiler-forbidden-') as name:
            root = Path(name)
            with self.assertRaisesRegex(ValueError, 'forbidden Bonaire instructions'):
                self.compile_fixture(root, assembly=' ds_read_b96 v[0:2], v3\n' + self.ASSEMBLY)
            self.assertFalse((root / 'output/kernels.bin').exists())


if __name__ == '__main__': unittest.main()
