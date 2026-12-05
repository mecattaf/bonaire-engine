"""Exercise installed control CLI admission without a render node or weights."""
import os
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest


class ControlCLI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if "BONAIRE_CONTROL" not in os.environ:
            raise unittest.SkipTest("set BONAIRE_CONTROL to the built control executable")

    def command(self, *args):
        return [*shlex.split(os.environ.get("BONAIRE_EMULATOR", "")),
                os.environ["BONAIRE_CONTROL"], *args]

    def test_help_declares_explicit_mtp_inputs(self):
        result = subprocess.run(self.command("--help"), capture_output=True, text=True, check=True)
        self.assertIn("--mtp-index", result.stdout)
        self.assertIn("--mtp-weights", result.stdout)
        self.assertIn("run-linux-trial", result.stdout)

    def test_unpaired_mtp_inputs_refuse_before_output_or_device_access(self):
        for option in ("--mtp-index", "--mtp-weights"):
            with self.subTest(option=option), tempfile.TemporaryDirectory() as temporary:
                output = Path(temporary) / "must-not-exist"
                args = ["run-linux-trial", "--allow-linux-source-inputs",
                        "--index", "/missing-index", "--weights", "/missing-weights",
                        "--kernels", "/missing-kernels", "--kernel-manifest", "/missing-manifest",
                        "--diag-kernels", "/missing-diag", "--lease", "/missing-lease",
                        "--prompt-tokens", "/missing-prompt", "--tokenizer", "/missing-tokenizer",
                        "--cost-profile", "/missing-profile", "--expected-gtt-bytes", "3623415808",
                        "--render-node", "/dev/this-node-must-not-be-opened", "--out", str(output),
                        option, "/missing-mtp"]
                result = subprocess.run(self.command(*args), capture_output=True, text=True)
                self.assertEqual(result.returncode, 20, result.stderr)
                self.assertFalse(output.exists())
                self.assertEqual(result.stdout, "")

    def test_invalid_work_bounds_refuse_without_device_access(self):
        for option, value in (("--max-new", "0"), ("--max-new", "1025"),
                              ("--context", "24576"), ("--prefill-batch", "32"),
                              ("--prefill-idle-ms", "1001"), ("--max-new", "-1")):
            with self.subTest(option=option, value=value):
                result = subprocess.run(self.command("run-linux-trial", option, value),
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 20)


if __name__ == "__main__":
    unittest.main()
