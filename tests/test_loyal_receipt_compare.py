# SPDX-License-Identifier: GPL-3.0-only
"""Synthetic receipts only. Optional preview contents are read for hashing, never run."""
import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from qualification.pups_check import check, compare, layer


BOOT = "eeeeeeee-ffff-0000-1111-222222222222"
NS = 10**9


def save(folder, name, *rows):
    (folder/name).write_text("".join(json.dumps(row)+"\n" for row in rows))


def hashes(folder):
    return {name: h for h,name in (r.split() for r in (folder/"SHA256SUMS").read_text().splitlines())}


def fixture(folder, name, t, *, boot=BOOT, irq=23, cpu="1", size=4096, lead=1):
    folder.mkdir(exist_ok=True)
    for k in ("status", "observer.status"):
        (folder/k).write_text("0\n")
    for k in ("stderr", "observer.stderr"):
        (folder/k).write_text("")
    (folder/"boot_id").write_text(boot+"\n")
    path = "qualification/pups_probe/observe.py"
    (folder/"observer.sha256").write_text(check.digest(check.BASE.parent/path)+"  "+path+"\n")
    for key,value in (("begin", t), ("end", t+7)):
        save(folder, key+".jsonl", dict(stage=name+"-443", boot_id=boot, monotonic_ns=value*NS))
    index = compare.ARMS.index(name)
    header = dict(scope=("attended, unqualified",layer.SCOPE,layer.GROUP_SCOPE)[index],
                  context=16384, chunk=64, policy=2, depth=4, direct=False, aio_overlap=False,
                  excluded=False, softirq_cpu=-1, softirq_pct=0.0, slots=(2701,2679,2566)[index],
                  load_ms=1500.0)
    n, count, engram, reads, ids, logits = layer.CASES["443"]
    if name == "group":
        count = 7689
    hits = (11601,18224,0)[index]
    out = dict(positions=n, input_reads=reads, unique_total=count, hits_total=hits,
               expert_bytes_total=(count-hits)*850688, engram_bytes_total=engram,
               console_qualified=False, peak_kib=4500000, major_faults=1, minor_faults=2,
               voluntary=3, involuntary=4, step_ms=4430.0-index*100, blocked_ms_total=100.0,
               mlp_ms_total=500.0, delta_ms_total=10.0, attention_ms_total=20.0, head_ms_total=30.0,
               top5=ids, logits=logits)
    save(folder, "stdout.jsonl", header, out)
    counters = dict.fromkeys(check.OBS_COUNTS.split(), 0)
    counters.update(irq=irq, nfs_mount_id=index+11, nfs_rsize=size, mem_available_kib=5800000,
                    collection_ns=500, monotonic_ns=(t-lead)*NS)
    cp = dict(irq_count=0,net_rx=0,processed=0,dropped=0,time_squeeze=0,ticks=100,softirq_ticks=0)
    first = dict(counters, schema="pups-probe-v1", kind="baseline", seq=0, boot_id=boot,
                 interface="eth0", cpus={cpu:cp}, nfs_server_read_bytes=12345678, nfs_read_ops=321)
    rows = [first]
    for i in range(index+1):
        now = (t+8+i)*NS
        rows.append(dict(first, kind="interval", seq=i+1, elapsed_ns=now-rows[-1]["monotonic_ns"],
                         monotonic_ns=now, cpus={cpu:dict(cp,softirq_pct=0.0)},
                         nfs_server_read_bytes=(90000 if i else (8192,0,4096)[index]),
                         nfs_read_ops=(24 if i else (2,0,1)[index]), rx_bytes=10100))
    save(folder, "observer.jsonl", *rows)


class ReceiptComparison(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        directory = os.environ.get("PUPS_COMPARE_PREVIEWS")
        if directory:
            previews = [Path(directory)/d for d in ("preview/trials",
                        "pups-layer-linux-jaguar-preview-20261222",
                        "pups-group-linux-jaguar-preview-20261222")]
        else:
            previews = [check.NATIVE, layer.DIRECTORY, layer.GROUP_DIRECTORY]
            # Only stand in for the extracted binary files in ordinary CI.
            def manifest(path, *, group=False):
                self.assertEqual(path, previews[2 if group else 1])
                return hashes(path)
            def original(path):
                self.assertEqual(path, previews[0])
                return hashes(path)
            for ctx in (patch.object(layer,"release",manifest), patch.object(check,"release",original)):
                ctx.start()
                self.addCleanup(ctx.stop)
        self.args = []
        self.cli = []
        for i,name in enumerate(compare.ARMS):
            folder = self.root/name
            fixture(folder, name, 5+20*i)
            self.args.append((folder,previews[i],i+1))
            self.cli.extend(["--"+name,str(folder),str(previews[i]),str(i+1)])

    def test_denominators_and_order(self):
        result = compare.compare(*self.args)
        self.assertFalse(result["console_qualified"] or result["admission_checked"] or
                         result["executable_identity_observed"] or result["causal_speedup_established"])
        self.assertEqual(result["order"], list(compare.ARMS))
        a,b,c = (result["arms"][k] for k in compare.ARMS)
        self.assertEqual(a["window_server_bytes_per_second"], 8192/9)
        self.assertEqual(a["window_server_bytes_per_read"],4096)
        self.assertEqual(a["step_ms_per_input"],10.0)
        self.assertIsNone(b["window_server_bytes_per_read"])
        self.assertEqual(c["system_window"]["nfs_server_read_bytes"],4096)
        self.assertEqual(c["system_window"]["rx_bytes"],10100)
        self.assertEqual((b["schedule_hits"],c["schedule_hits"]), (18224,0))
        self.assertEqual(result["differences"]["group_minus_layer"]["expert_bytes"],0)
        self.assertEqual(result["differences"]["group_minus_layer"]["nfs_server_read_bytes"],4096)
        self.assertEqual(result["differences"]["layer_minus_control"]["expert_bytes"],-5634106624)
        fixture(self.root/"control","control",70)
        self.assertEqual(compare.compare(*self.args)["order"],["layer","group","control"])

    def test_mismatch_and_overlap(self):
        for opts in (dict(boot=BOOT.replace("e","a")), dict(size=65536), dict(irq=21), dict(cpu="0")):
            fixture(self.root/"group","group",45,**opts)
            with self.assertRaisesRegex(ValueError,"unlike"):
                compare.compare(*self.args)
        # Trials [25,32] and [33,40] are disjoint, but one envelope reaches inside the other.
        for start in (26,33):
            fixture(self.root/"group","group",start,lead=2)
            with self.assertRaisesRegex(ValueError,"intersects"):
                compare.compare(*self.args)
        # Unused padding can overlap without reaching the other trial.
        fixture(self.root/"group","group",34,lead=1)
        self.assertEqual(compare.compare(*self.args)["order"],list(compare.ARMS))

    def test_wrong_schedule_or_incomplete_receipt(self):
        group = self.root/"group"
        head, row = check.records(group/"stdout.jsonl",2)
        save(group,"stdout.jsonl",head,dict(row,unique_total=25913,hits_total=18224))
        with self.assertRaisesRegex(ValueError,"unique_total"):
            compare.compare(*self.args)
        save(group,"stdout.jsonl",head,row)
        (group/"end.jsonl").unlink()
        with self.assertRaises(OSError):
            compare.compare(*self.args)

    def test_no_missing_or_duplicate_arm(self):
        for args in (self.cli[:-4], self.cli+self.cli[-4:]):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as exc:
                compare.main(args)
            self.assertEqual(exc.exception.code, 2)

    def test_exit_and_no_partial_report(self):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            self.assertEqual(compare.main(self.cli),0)
            first = stdout.getvalue()
            self.assertEqual(compare.main(self.cli),0)
            self.assertEqual(stdout.getvalue(),first*2)
            (self.root/"group"/"observer.status").write_text("40\n")
            self.assertEqual(compare.main(self.cli),40)
            self.assertEqual(stdout.getvalue(),first*2)
        self.assertIn("observer.status was 40",stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
