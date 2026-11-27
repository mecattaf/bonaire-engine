"""Integration contract: crash-first records, explicit mock evidence and no false gates."""
import importlib.util
import json
import hashlib
import os
from pathlib import Path
import subprocess
import shlex
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("result_contract", ROOT / "bench/results.py")
results = importlib.util.module_from_spec(spec)
spec.loader.exec_module(results)
DIAG = os.environ.get("BONAIRE_DIAG")
GOVERNOR = os.environ.get("BONAIRE_GOVERNOR")
EMULATOR = shlex.split(os.environ.get("BONAIRE_EMULATOR", ""))
def command(binary, *arguments):
    return EMULATOR + [binary, *arguments]

@unittest.skipUnless(DIAG and GOVERNOR, "set BONAIRE_DIAG and BONAIRE_GOVERNOR to built tools")
class DiagnosticIntegration(unittest.TestCase):
    def test_dry_run_every_probe_uses_mock_and_never_passes_gate(self):
        with tempfile.TemporaryDirectory(prefix="bnr-diag-") as directory:
            for probe in ("identity", "selftest", "clocks", "capacity", "coherence", "route", "dispatch", "submissions", "reset", "kernel-lab"):
                out = Path(directory) / probe
                run = subprocess.run(command(DIAG, probe, "--dry-run", "--out", str(out)), capture_output=True, text=True)
                self.assertEqual(run.returncode, 0, run.stderr)
                record = json.loads((out / "run.json").read_text())
                results.validate_run(record)
                self.assertFalse(record["passed_gate"])
                self.assertEqual(record["artifacts"]["runtime_sha256"], hashlib.sha256(Path(DIAG).read_bytes()).hexdigest())
                self.assertEqual(record["gate_verdict"], "dry_run")
                values = json.loads((out / "probe.json").read_text())
                self.assertEqual(values["backend"], "mock")
                self.assertTrue(values["cpu_gpu_addresses_differ"])
                self.assertFalse(values["gpu_dispatched"])
    def test_infrastructure_failure_keeps_first_record(self):
        with tempfile.TemporaryDirectory(prefix="bnr-diag-fail-") as directory:
            out = Path(directory) / "run"
            run = subprocess.run(command(DIAG, "selftest", "--out", str(out)), capture_output=True)
            self.assertEqual(run.returncode, 20)
            record = json.loads((out / "run.json").read_text())
            results.validate_run(record)
            self.assertEqual(record["exit_code"], 20)
            self.assertFalse(record["passed_gate"])
    def test_unimplemented_probe_is_explicit_and_existing_run_is_preserved(self):
        with tempfile.TemporaryDirectory(prefix="bnr-diag-unsupported-") as directory:
            out = Path(directory) / "run"
            run = subprocess.run(command(DIAG, "reset", "--out", str(out)), capture_output=True)
            self.assertEqual(run.returncode, 30)
            before = (out / "run.json").read_bytes()
            record = json.loads(before)
            results.validate_run(record)
            self.assertEqual(record["gate_verdict"], "unsupported")
            run = subprocess.run(command(DIAG, "reset", "--out", str(out)), capture_output=True)
            self.assertEqual(run.returncode, 20)
            self.assertEqual((out / "run.json").read_bytes(), before)
    def test_governor_fake_sysfs_and_explicit_revocation(self):
        with tempfile.TemporaryDirectory(prefix="bnr-governor-fixture-") as directory:
            root = Path(directory)
            for i, (name, value) in enumerate((("ps4_fan", "65000"), ("k10temp", "67000"))):
                hwmon = root / "sys/class/hwmon" / ("hwmon" + str(i))
                hwmon.mkdir(parents=True)
                (hwmon / "name").write_text(name + "\n")
                (hwmon / "temp1_input").write_text(value + "\n")
            boot = root / "proc/sys/kernel/random"
            boot.mkdir(parents=True)
            (boot / "boot_id").write_text("1234-abcd\n")
            (root / "proc/meminfo").write_text("MemAvailable: 1024000 kB\n")
            lease, log = root / "lease", root / "telemetry.csv"
            run = subprocess.run(command(GOVERNOR, "--lease", str(lease), "--telemetry", str(log), "--sys-root", str(root / "sys"), "--proc-root", str(root / "proc"), "--samples", "1"), capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertIn(",65.000,67.000,0,1048576000,", log.read_text())
            self.assertEqual(lease.read_text().split()[3], "4")

if __name__ == "__main__":
    unittest.main()
