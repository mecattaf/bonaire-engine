"""Dependency selection tests: no HIP library is loaded and no GPU is opened."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/compile'))
import compile_lab
import lab_hip


class DependencyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='bonaire-dependency-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.declared = self.root / 'declared'
        self.historical = self.root / 'historical'
        self.explicit = self.root / 'explicit'
        for path in (self.declared, self.historical, self.explicit):
            path.write_bytes(b'fixture, never loaded')

    def test_hip_environment_overrides_existing_historical_caller(self):
        with mock.patch.dict(os.environ, {'BONAIRE_HIP_LIBRARY': str(self.declared)}, clear=True):
            self.assertEqual(lab_hip.resolve_hip_library(self.historical), self.declared.resolve())

    def test_missing_hip_override_never_falls_back_or_loads(self):
        with mock.patch.dict(os.environ, {'BONAIRE_HIP_LIBRARY': str(self.root / 'missing')}, clear=True), \
             mock.patch.object(lab_hip, 'HIP', str(self.historical)), \
             mock.patch.object(lab_hip.c, 'CDLL') as loader:
            with self.assertRaisesRegex(RuntimeError, 'BONAIRE_HIP_LIBRARY'):
                lab_hip.Hip(self.historical)
            loader.assert_not_called()

    def test_historical_fallback_exists_or_refuses(self):
        with mock.patch.dict(os.environ, {}, clear=True), mock.patch.object(lab_hip, 'HIP', str(self.historical)):
            self.assertEqual(lab_hip.resolve_hip_library(), self.historical.resolve())
            self.historical.unlink()
            with self.assertRaises(RuntimeError):
                lab_hip.resolve_hip_library()

    def test_linker_explicit_then_environment_then_existing_fallback(self):
        with mock.patch.dict(os.environ, {'BONAIRE_LAB_LINKER': str(self.declared)}, clear=True):
            self.assertEqual(compile_lab.resolve_tool(str(self.explicit), 'BONAIRE_LAB_LINKER', str(self.historical)), str(self.explicit.resolve()))
            self.assertEqual(compile_lab.resolve_tool(None, 'BONAIRE_LAB_LINKER', str(self.historical)), str(self.declared.resolve()))
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(compile_lab.resolve_tool(None, 'BONAIRE_LAB_LINKER', str(self.historical)), str(self.historical.resolve()))

    def test_missing_explicit_linker_and_directory_are_refused(self):
        with mock.patch.dict(os.environ, {'BONAIRE_LAB_LINKER': str(self.declared)}, clear=True):
            with self.assertRaisesRegex(ValueError, 'BONAIRE_LAB_LINKER'):
                compile_lab.resolve_tool(str(self.root / 'missing'), 'BONAIRE_LAB_LINKER', str(self.historical))
            with self.assertRaises(ValueError):
                compile_lab.resolve_tool(str(self.root), 'BONAIRE_LAB_LINKER', str(self.historical))

    def test_multicall_linker_alias_name_is_preserved(self):
        target = self.root / 'lld'
        target.write_bytes(b'fixture')
        alias = self.root / 'ld.lld'
        alias.symlink_to(target)
        self.assertEqual(compile_lab.resolve_tool(str(alias), 'BONAIRE_LAB_LINKER', str(self.historical)), str(alias.absolute()))

    def test_wrong_linker_version_fails_before_compilation(self):
        shell = shutil.which('sh')
        self.explicit.write_text('#!' + shell + '\nprintf "clang version 21.1.8\\n"\n')
        self.declared.write_text('#!' + shell + '\nprintf "LLD 23.0.0\\n"\n')
        self.explicit.chmod(0o755)
        self.declared.chmod(0o755)
        out = self.root / 'not-created'
        result = subprocess.run([sys.executable, str(ROOT / 'tools/compile/compile_lab.py'),
            str(self.root / 'unused.cl'), '--out', str(out), '--clang', str(self.explicit),
            '--lld', str(self.declared)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 20)
        self.assertIn('pinned LLD22', result.stderr)
        self.assertFalse(out.exists())


if __name__ == '__main__':
    unittest.main()
