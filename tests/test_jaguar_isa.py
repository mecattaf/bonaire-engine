"""Check real instruction encodings at the Jaguar AVX/AVX2 boundary."""
import importlib.util
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location(
    "check_jaguar", Path(__file__).resolve().parents[1] / "tools/check_jaguar.py"
)
AUDITOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AUDITOR)


@unittest.skipUnless(shutil.which("cc") and shutil.which("objdump"), "assembler and objdump required")
class JaguarISA(unittest.TestCase):
    def assemble_and_audit(self, instructions):
        with tempfile.TemporaryDirectory(prefix="jaguar-isa-") as temporary:
            source = Path(temporary) / "fixture.s"
            binary = Path(temporary) / "fixture.o"
            source.write_text(".intel_syntax noprefix\n.text\n" + instructions + "\nret\n")
            subprocess.run(["cc", "-c", str(source), "-o", str(binary)], check=True)
            return AUDITOR.audit(binary)

    def test_avx_vptest_and_permute_are_allowed(self):
        result = self.assemble_and_audit("vptest ymm0, ymm1\nvpermilps ymm0, ymm1, 0")
        self.assertTrue(result["passed"], result)

    def test_avx2_integer_ymm_is_rejected(self):
        result = self.assemble_and_audit("vpaddd ymm0, ymm1, ymm2")
        self.assertEqual([x["reason"] for x in result["forbidden"]], ["AVX2 integer YMM"])

    def test_fma_and_bmi2_are_rejected(self):
        result = self.assemble_and_audit("vfmadd132ps ymm0, ymm1, ymm2\npdep rax, rbx, rcx")
        self.assertEqual([x["reason"] for x in result["forbidden"]], ["FMA", "BMI2"])


if __name__ == "__main__":
    unittest.main()
