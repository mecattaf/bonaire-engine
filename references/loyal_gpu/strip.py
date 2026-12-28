# SPDX-License-Identifier: GPL-3.0-only
"""One authenticated strip-cache owner, its coherent HIP arena, and wave64 jobs."""

from collections import Counter
import ctypes as c
import os
from pathlib import Path
import subprocess
import tempfile

import numpy as np

from engines.loyal.plan import SLOT
from engines.loyal.prepare import ASSETS
from references.loyal_gpu.device import ROOT, digest


class Work(c.Structure):
    _fields_ = [
        ("ticket", c.c_uint64),
        ("count", c.c_uint),
        ("last", c.c_uint),
        ("id", c.c_uint32 * 16),
        ("gate_up", c.c_uint32 * 4 * 16),
        ("down", c.c_uint32 * 4 * 16),
        ("start", c.c_uint16 * 17),
        ("occurrence", c.c_uint16 * 2048),
    ]


class Mapping(c.Structure):
    _fields_ = [("base", c.c_void_p), ("slots", c.c_size_t)]


def library():
    p, size = c.c_void_p, c.c_size_t
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "strip.so"
        src = ROOT / "engines/loyal"
        subprocess.run(
            [
                os.environ.get("BONAIRE_LOYAL_CLANG", "clang"),
                "-std=c11",
                "-O3",
                "-march=btver2",
                "-Werror",
                "-Wall",
                "-Wextra",
                "-fPIC",
                "-shared",
                "-DLOYAL_STRIP_EXPERIMENT=1",
                "-pthread",
                "-I",
                str(ROOT / "common"),
                "-I",
                str(src),
                str(ROOT / "common/hash.c"),
                str(Path(__file__).with_suffix(".c")),
                *(str(src / f"{name}.c") for name in ("bank", "cache", "readers")),
                str(src / "bonaire/strip_jobs.c"),
                "-o",
                str(path),
            ],
            check=True,
        )
        lib = c.CDLL(str(path))
    lib.strip_work_bytes.restype = size
    if lib.strip_work_bytes() != c.sizeof(Work):
        raise ValueError("strip ABI mismatch")
    lib.loyal_bank_open.argtypes = [c.c_char_p]
    lib.loyal_bank_open.restype = p
    lib.loyal_bank_close.argtypes = [p]
    lib.loyal_bank_close.restype = None
    lib.loyal_bank_reads.argtypes = [p]
    lib.loyal_bank_reads.restype = c.c_uint64
    lib.loyal_bank_verified_slots.argtypes = [p]
    lib.loyal_bank_verified_slots.restype = c.c_uint64
    lib.loyal_strip_create.argtypes = [p, size, p, size, p, p, p]
    lib.loyal_strip_create.restype = p
    lib.loyal_strip_enable_tail.argtypes = [p]
    lib.loyal_strip_describe.argtypes = [p, p, c.c_uint, c.c_uint, c.c_uint, p, p, p, p]
    lib.loyal_strip_begin.argtypes = [p, c.c_uint, c.c_uint, p]
    lib.loyal_strip_next.argtypes = [p, c.POINTER(Work)]
    lib.loyal_strip_retire.argtypes = [p, c.c_uint64, c.c_int]
    lib.loyal_strip_stats.argtypes = [p, p]
    lib.loyal_strip_destroy.argtypes = [p]
    return lib


def plus(ptr, n):
    return c.c_void_p(ptr.value + n)


def jobs(work, ids, slots, seen, covered, width):
    """Check all spans and consumers before building either dispatch table."""
    if (
        width not in (1, 2, 4, 8)
        or not 1 <= work.count <= 16
        or work.last not in (0, 1)
        or work.start[0]
        or work.start[work.count] > len(ids)
        or not work.ticket
    ):
        raise ValueError("bad strip header")
    bundles = {k: [] for k in (8, 4, 2, 1) if k <= width}
    for j in range(work.count):
        e, off = work.id[j], work.gate_up[j][0]
        if (
            e > 255
            or e in seen
            or off % SLOT
            or off >= slots * SLOT
            or work.gate_up[j][:] != [off, (e % 64) * 2 % 5, off + 435968, (off + 419584) // 2]
            or work.down[j][:] != [off + 567040, e % 64 % 5, off + 785152, (off + 776960) // 2]
        ):
            raise ValueError("bad strip planes")
        seen.add(e)
        start, end = work.start[j], work.start[j + 1]
        if not start < end <= len(ids):
            raise ValueError("invalid consumer range")
        occ = work.occurrence[start:end]
        for i in occ:
            if i >= len(ids) or covered[i] or int(ids[i]) != e:
                raise ValueError("missing or duplicate consumer")
            covered[i] = 1
        for k, group in bundles.items():
            while end - start >= k:
                group.append((j, start, work.occurrence[start : start + k]))
                start += k
    if bool(work.last) != bool(all(covered)):
        raise ValueError("incomplete coverage")
    n = sum(len(group) for group in bundles.values())
    plan = np.zeros((2, n, 16), dtype="<u4")
    runs = []
    at = 0
    for k, group in bundles.items():
        if not group:
            continue
        runs.append((k, len(group), at))
        for j, first, occ in group:
            plan[0, at, :4] = work.gate_up[j][:]
            plan[1, at, :4] = work.down[j][:]
            plan[:, at, 4] = first
            plan[:, at, 5 : 5 + k] = occ
            at += 1
    return plan, runs


class Owner:
    """No mutation between ticket issue and the final dispatch fence."""

    def __init__(self, dev, bank, rows, slots=1958, hosts=2048, *, tail=False):
        if not (1 <= rows <= 256 and 24 <= slots <= 1958 and 8 <= hosts <= 3625):
            raise ValueError("invalid owner bounds")
        self.d, self.rows, self.slots = dev, rows, slots
        self.lib = library()
        for name, sha in ASSETS.items():
            if digest(bank / name) != sha:
                raise ValueError(f"wrong expert asset {name}")
        self.steps, self.signs, self.short = [
            dev.write(name, np.fromfile(bank / name, "<f4"))
            for name in ("steps.f32", "signs-2048.f32", "signs-512.f32")
        ]
        self.host = np.empty(hosts * SLOT, dtype="u1")
        self.mapped, self.arena = c.c_void_p(), c.c_void_p()
        self.owner = None
        self.stats = Counter()
        self.bank = self.lib.loyal_bank_open(bytes(bank))
        if not self.bank:
            raise ValueError("bad bank")
        try:
            dev.hip.call(
                "hipHostMalloc",
                c.byref(self.mapped),
                c.c_size_t(slots * SLOT),
                c.c_uint(0x40000002),
            )
            dev.hip.call("hipHostGetDevicePointer", c.byref(self.arena), self.mapped, c.c_uint(0))
            part = Mapping(self.mapped, slots)
            self.owner = self.lib.loyal_strip_create(
                c.byref(part),
                1,
                self.host.ctypes.data,
                self.host.nbytes,
                self.lib.loyal_bank_read,
                self.lib.strip_read_runs if tail else self.lib.strip_read_many,
                self.bank,
            )
            if not self.owner:
                raise ValueError("cache initialization failed")
            if tail and self.lib.loyal_strip_enable_tail(self.owner):
                raise ValueError("tail admission failed")
        except Exception:
            self.close()
            raise

    def close(self):
        self.d.sync()
        if self.lib.loyal_strip_destroy(self.owner):
            raise ValueError("pending ticket, allocations retained")
        self.lib.loyal_bank_close(self.bank)
        if self.mapped.value:
            self.d.hip.call("hipHostFree", self.mapped)

    def counters(self):
        out = (c.c_uint64 * 6)()
        if self.lib.loyal_strip_stats(self.owner, c.byref(out)):
            raise ValueError("incomplete layer")
        result = dict(
            zip(("routes", "file", "gpu_hit", "host_hit", "gpu_writes", "gpu_reads"), out)
        )
        if result["file"] != self.lib.loyal_bank_verified_slots(self.bank) or result["gpu_reads"]:
            raise ValueError("cache integrity")
        result["preads"] = self.lib.loyal_bank_reads(self.bank)
        return dict(**result, **self.stats)

    def _buf(self, name, size):
        return self.d.buffer(("strip", name), self.rows * size)

    def _put(self, name, size, x):
        ptr = self._buf(name, size)
        if x.nbytes > self.rows * size or not x.flags.c_contiguous:
            raise ValueError("strip buffer overflow")
        self.d.hip.call("hipMemcpy", ptr, x.ctypes.data, x.nbytes, 1)
        return ptr

    def describe(self, work, ids, seen, covered, width):
        # The portable C path supplies every descriptor used on the GPU.
        # Independently reconstruct it for this lab, including padding.
        used = np.array(covered, dtype="u1")
        groups = np.empty((4, 3), dtype="<u4")
        planes = np.empty((2, ids.size, 16), dtype="<u4")
        count = self.lib.loyal_strip_describe(
            c.byref(work),
            ids.ctypes.data,
            len(ids),
            self.slots,
            width,
            used.ctypes.data,
            groups.ctypes.data,
            planes[0].ctypes.data,
            planes[1].ctypes.data,
        )
        if not 1 <= count <= ids.size:
            raise ValueError("native job rejection")
        actual = np.ascontiguousarray(planes[:, :count])
        launch = [tuple(row) for row in groups.tolist() if row[0]]
        plan, runs = jobs(work, ids.ravel(), self.slots, seen, covered, width)
        if actual.tobytes() != plan.tobytes() or launch != runs or used.tobytes() != bytes(covered):
            raise ValueError("descriptor mismatch")
        return actual, launch

    def _dispatch(self, work, plan, runs, rot, out):
        gu = self._buf("gu", 8 * 1024 * 4)
        mid = self._buf("mid", 8 * 512 * 4)
        ptr = self._put("plan", 2 * 8 * 64, plan)
        for k, n, start in runs:
            self.d.launch(
                f"loyal_strip_gate_{k}",
                1024 * n,
                self.arena,
                plus(ptr, start * 64),
                self.steps,
                rot,
                gu,
            )
            self.stats[f"bundles_{k}"] += n
        nocc = work.start[work.count]
        self.d.launch("loyal_silu_fwht", nocc, gu, self.short, mid)
        for k, n, start in runs:
            desc = plus(ptr, (plan.shape[1] + start) * 64)
            self.d.launch(f"loyal_strip_down_{k}", 2048 * n, self.arena, desc, self.steps, mid, out)
        self.stats["stages"] += 1
        self.stats["consumers"] += nocc
        self.stats["unique"] += work.count

    def evaluate(self, layer, h, ids, weights, width=8):
        n = len(h)
        if (
            h.shape != (n, 2048)
            or not 1 <= n <= self.rows
            or not 0 <= layer < 40
            or ids.shape != (n, 8)
            or ids.dtype != np.uint32
            or not ids.flags.c_contiguous
            or weights.shape != (n, 8)
            or h.dtype != np.float32
            or weights.dtype != np.float32
            or width not in (1, 2, 4, 8)
        ):
            raise ValueError("invalid tile")
        src = self._put("source", 2048 * 4, h)
        w = self._put("weights", 8 * 4, weights)
        rot = self._buf("rot", 2048 * 4)
        out = self._buf("down", 8 * 2048 * 4)
        if self.lib.loyal_strip_begin(self.owner, layer, n, ids.ctypes.data):
            raise ValueError("invalid route sequence")
        self.d.launch("loyal_fwht", n * 4, src, self.signs, rot, 4)
        seen = set()
        covered = bytearray(n * 8)
        while True:
            work = Work()
            if self.lib.loyal_strip_next(self.owner, c.byref(work)):
                raise ValueError("strip read failed")
            status = 2
            try:
                plan, runs = self.describe(work, ids, seen, covered, width)
                self._dispatch(work, plan, runs, rot, out)
                status = 1
            finally:
                # A failed sync must leave this owner pinned. No reuse after a lost fence.
                self.d.sync()
                if self.lib.loyal_strip_retire(self.owner, work.ticket, status) and status == 1:
                    raise ValueError("strip retirement failed")
            if work.last:
                break
        mix = self._buf("mix", 2048 * 4)
        self.d.launch("loyal_strip_mix", 8 * n, out, w, mix)
        return mix
