"""Integration contract: crash-first records, explicit mock evidence and no false gates."""
import importlib.util
import json
import hashlib
import os
from pathlib import Path
import subprocess
import shlex
import signal
import tempfile
import time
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

def governor_fixture(root):
    for i, (name, value) in enumerate((("ps4_fan", "65000"), ("k10temp", "67000"))):
        hwmon = root / "sys/class/hwmon" / ("hwmon" + str(i))
        hwmon.mkdir(parents=True)
        (hwmon / "name").write_text(name + "\n")
        (hwmon / "temp1_input").write_text(value + "\n")
        if name == "ps4_fan":
            (hwmon / "temp1_crit").write_text("75000\n")
    boot = root / "proc/sys/kernel/random"
    boot.mkdir(parents=True)
    (boot / "boot_id").write_text("1234-abcd\n")
    (root / "proc/meminfo").write_text("MemAvailable: 1024000 kB\n")

def governor_command(root, telemetry, *arguments):
    return command(GOVERNOR, "--lease", str(root / "lease"), "--telemetry", str(telemetry),
                   "--sys-root", str(root / "sys"), "--proc-root", str(root / "proc"), *arguments)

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
            governor_fixture(root)
            lease, log = root / "lease", root / "telemetry.csv"
            run = subprocess.run(command(GOVERNOR, "--lease", str(lease), "--telemetry", str(log), "--sys-root", str(root / "sys"), "--proc-root", str(root / "proc"), "--samples", "1"), capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertIn(",65.000,67.000,0,1048576000,", log.read_text())
            self.assertTrue(log.read_text().splitlines()[1].endswith(",75.000"))
            self.assertEqual(lease.read_text().split()[3], "4")
            for value in (None, "80000", "75001", "not-a-temperature"):
                with self.subTest(fan_target=value):
                    target = root / "sys/class/hwmon/hwmon0/temp1_crit"
                    if value is None:
                        target.unlink()
                    else:
                        target.write_text(value + "\n")
                    unsafe_log = root / ("unsafe-" + str(value) + ".csv")
                    run = subprocess.run(command(GOVERNOR, "--lease", str(lease), "--telemetry", str(unsafe_log), "--sys-root", str(root / "sys"), "--proc-root", str(root / "proc"), "--samples", "1"), capture_output=True, text=True)
                    self.assertEqual(run.returncode, 40, run.stderr)
                    self.assertEqual(lease.read_text().split()[3], "4")
                    self.assertEqual(unsafe_log.read_text().splitlines()[1].split(",")[3], "4")
    def test_only_one_governor_can_issue_a_lease(self):
        with tempfile.TemporaryDirectory(prefix="bnr-governor-owner-") as directory:
            root = Path(directory)
            governor_fixture(root)
            lease, log = root / "lease", root / "first.csv"
            first = subprocess.Popen(governor_command(root, log), stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, text=True)
            try:
                deadline = time.monotonic() + 5
                while time.monotonic() < deadline:
                    if first.poll() is not None:
                        self.fail("first governor exited before issuing a valid lease")
                    if lease.exists() and lease.read_text().split()[3] == "0":
                        break
                    time.sleep(0.01)
                else:
                    self.fail("first governor did not issue a valid lease")
                competing_log = root / "second.csv"
                second = subprocess.run(governor_command(root, competing_log, "--samples", "1"),
                                        capture_output=True, text=True, timeout=5)
                self.assertEqual(second.returncode, 20, second.stderr)
                self.assertFalse(competing_log.exists())
                self.assertEqual(lease.read_text().split()[3], "0")
            finally:
                first.send_signal(signal.SIGTERM)
                try:
                    stdout, stderr = first.communicate(timeout=5)
                except subprocess.TimeoutExpired:
                    first.kill()
                    first.communicate()
                    self.fail("first governor did not terminate")
            self.assertEqual(first.returncode, 0, stderr)
            self.assertEqual(lease.read_text().split()[3], "4")
            # The OS releases ownership; no stale PID cleanup or unlink is needed.
            third = subprocess.run(governor_command(root, root / "third.csv", "--samples", "1"),
                                   capture_output=True, text=True, timeout=5)
            self.assertEqual(third.returncode, 0, third.stderr)
    def test_failed_start_revokes_a_predecessor_lease(self):
        with tempfile.TemporaryDirectory(prefix="bnr-governor-start-") as directory:
            root = Path(directory)
            governor_fixture(root)
            lease, log = root / "lease", root / "existing.csv"
            lease.write_text("BNRLEASE1 1234-abcd 100 0 64 0\n")
            log.write_text("prior telemetry must be preserved\n")
            run = subprocess.run(governor_command(root, log, "--samples", "1"),
                                 capture_output=True, text=True, timeout=5)
            self.assertEqual(run.returncode, 20, run.stderr)
            self.assertEqual(log.read_text(), "prior telemetry must be preserved\n")
            self.assertEqual(lease.read_text().split()[3], "4")

if __name__ == "__main__":
    unittest.main()
