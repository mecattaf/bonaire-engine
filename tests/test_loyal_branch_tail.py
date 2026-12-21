# SPDX-License-Identifier: GPL-3.0-only
"""Test branch rewind precisely where the first complete index group can be evicted."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
C = "engines/loyal/index.c"
CPP = "tests/loyal_branch_tail.cpp"
INPUTS = (C, CPP, "engines/loyal/index.h", "engines/loyal/storage/records.h",
          "engines/loyal/pups/branch_point.h")
FLAGS = ["-O3", "-Wall", "-Wextra", "-Werror", "-fno-math-errno", "-ffp-contract=off"]


def run(arch):
    with tempfile.TemporaryDirectory() as folder:
        obj = Path(folder) / "index.o"
        binary = Path(folder) / "tail"
        flags = [*FLAGS, f"-march={arch}"]
        subprocess.run(["gcc", "-std=c11", *flags, "-c", C, "-o", obj], cwd=ROOT, check=True)
        subprocess.run(["g++", "-std=c++17", *flags, "-I.", CPP, obj, "-lm", "-o", binary],
                       cwd=ROOT, check=True)
        return [json.loads(row) for row in subprocess.check_output([binary]).splitlines()]


def evidence():
    results = {"x86-64": run("x86-64")}
    cpu = Path("/proc/cpuinfo")
    if cpu.is_file() and "avx" in cpu.read_text().split():
        results["btver2"] = run("btver2")
    return dict(scope="Host-only synthetic projections and stub Model. Real BranchPoint and index.c. "
                      "Visits all ten attention index states through position count 2056. "
                      "No actual weights, KV values, logits or thermal admission.",
                console_qualified=False, flags=FLAGS, results=results,
                versions={tool: subprocess.check_output([tool, "-dumpfullversion"], text=True).strip()
                          for tool in ("gcc", "g++")},
                sha256={p: sha256((ROOT / p).read_bytes()).hexdigest() for p in INPUTS})


@unittest.skipUnless(shutil.which("gcc") and shutil.which("g++"), "requires GCC and G++")
class BranchTailTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = evidence()

    def test_exact_fresh_and_reset(self):
        for arch, rows in self.report["results"].items():
            with self.subTest(arch=arch):
                self.assertEqual([(r["prefix"], r["pending_rows"], r["matched_layer_steps"])
                                  for r in rows], [(2049, 1, 70), (2050, 2, 60), (2051, 3, 50)])

    def test_stale_tail_is_detected(self):
        for arch, rows in self.report["results"].items():
            with self.subTest(arch=arch):
                self.assertEqual([r["stale_layers_diverging_at_2052"] for r in rows], [10, 10, 10])


if __name__ == "__main__":
    if sys.argv[1:] == ["--evidence"]:
        print(json.dumps(evidence(), indent=2))
    else:
        unittest.main()
