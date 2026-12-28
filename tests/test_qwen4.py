# SPDX-License-Identifier: GPL-3.0-only
"""Weight-free Qwen4Exp CPU contract tests."""

import ctypes as c
import hashlib
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
from engines.common.local_files import mount_type

import numpy as np

from engines.qwen4 import pack
from engines.qwen4.graph import Pool, Selector, SIZES, MULT, OFFSETS
from engines.qwen4.residency import Exclusive
from engines.qwen4.promote import Promote, Mixed
from references.loyal_trace import ngram_ids


def tiny():
    # A complete one-tensor GGUF permits real rejection tests using a toy pin.
    name = b"a"
    header = struct.pack("<4sIQQQ", b"GGUF", 3, 1, 0, len(name)) + name
    header += struct.pack("<IQIQ", 1, 32, 6, 0)
    header += bytes(-len(header) % 32)
    raw = header + bytes(range(22))

    def h(data):
        return hashlib.sha256(data).hexdigest()

    pin = pack.Pin("tiny", len(raw), len(header), h(header), h(raw), range(0))
    return raw, pin


class TestMount(unittest.TestCase):
    def test_exact_mount(self):
        for fs in ("nfs", "nfs4", "virtiofs", "cifs", "fuse.sshfs", "overlay"):
            with self.assertRaises(ValueError):
                mount_type(25, f"25 9 0:18 / / rw - {fs} /dev/foo rw")
        self.assertEqual(mount_type(3, "3 1 8:7 / / ro - ufs /dev/sda27 ro"), ("ufs", "/dev/sda27"))
        with self.assertRaises(ValueError):
            mount_type(2, "3 1 8:7 / / ro - ufs /dev/sda27 ro")


@patch("engines.qwen4.pack.require_regular_local", lambda fd: None)
class TestPack(unittest.TestCase):
    def test_roundtrip(self):
        raw, pin = tiny()
        with tempfile.TemporaryDirectory() as root:
            a = Path(root) / "tiny.gguf"
            b = Path(root) / "tiny.bq4"
            a.write_bytes(raw)
            layout = pack.prepare(a, b, pin)
            self.assertEqual(layout.tensors["a"]["codec"], "Q5_0")
            self.assertEqual(layout.bank % 4096, 0)
            with self.assertRaises(FileExistsError):
                pack.prepare(a, b, pin)
            with b.open("rb") as f:
                self.assertEqual(b"".join(layout.source_order(f.fileno())), raw)
            good = b.read_bytes()
            # Version, source metadata, tensor and alignment fill are all bound.
            for off in (0, len(pack.MAGIC), layout.dense["a"], len(good) - 1):
                damaged = bytearray(good)
                damaged[off] ^= 1
                b.write_bytes(damaged)
                with b.open("rb") as f, self.assertRaises(ValueError):
                    pack.verify(f.fileno(), pin)
            b.write_bytes(good[:-1])
            with b.open("rb") as f, self.assertRaises(ValueError):
                pack.verify(f.fileno(), pin)

    def test_failed_install_is_not_published(self):
        raw, pin = tiny()
        with tempfile.TemporaryDirectory() as root:
            src = Path(root) / "input"
            dst = Path(root) / "output"
            for data in (raw[:-1], raw[:-1] + b"!", bytes(len(raw))):
                src.write_bytes(data)
                with self.assertRaises(ValueError):
                    pack.prepare(src, dst, pin)
                self.assertFalse(dst.exists())
                self.assertEqual(list(Path(root).iterdir()), [src])

    def test_source_rows(self):
        # The Q5_0 table has 88-byte rows. An unaligned row can span two pages.
        ids = ngram_ids([0], MULT, SIZES, OFFSETS)[-1]
        self.assertEqual(int(ids[1]), 15210690)
        self.assertEqual((436604192 + 88 * int(ids[1])) % 4096, 4048)
        self.assertEqual(
            ngram_ids([3, 248044, 19], MULT, SIZES, OFFSETS)[-1].tolist(),
            ngram_ids([19], MULT, SIZES, OFFSETS)[-1].tolist(),
        )
        self.assertFalse(np.array_equal(ngram_ids([3, 248046, 0], MULT, SIZES, OFFSETS)[-1], ids))


class Device:
    """Track actual uploaded data on the host. No driver interaction."""

    def __init__(self):
        self.hip = self
        self.storage = {}

    def buffer(self, key, nbytes):
        self.storage[key] = c.create_string_buffer(nbytes)
        return c.cast(self.storage[key], c.c_void_p)

    def call(self, name, dst, src, nbytes, kind):
        if (name, kind) != ("hipMemcpy", 1):
            raise AssertionError("unexpected device read or API")
        c.memmove(dst, src, nbytes)

    def write(self, key, values):
        return values.copy()


class TestPool(unittest.TestCase):
    stride = {layer: 32 for layer in range(40)}

    expert = pack.Layout.expert

    def record(self, layer, expert):
        if not 0 <= expert < 256:
            raise ValueError("bad id")
        return (256 * layer + expert) * 32, 32

    def test_saturated(self):
        rng = np.random.default_rng(20261228)
        bank = rng.bytes(40 * 256 * 32)
        d = Device()
        with tempfile.TemporaryFile() as f:
            f.write(bank)
            f.flush()
            # Include an all-transient device and the minimum LRU size.
            for pool in (
                Pool(d, 32, 8, "a"),
                Exclusive(d, 32, 8, "b", host=8, half_life=2),
                Exclusive(d, 32, 17, "c", host=24, half_life=1),
                Promote(d, 32, 9, "promote-small", host=8, half_life=1),
                Promote(d, 32, 17, "promote", host=24, half_life=1),
                Mixed(d, 32, 17, "mixed", host=24, half_life=8),
            ):
                for p in range(4000):
                    layer = p % 2
                    ids = rng.choice(18, size=8, replace=False)
                    base, offsets = pool.gather(self, f.fileno(), layer, ids)
                    self.assertEqual(len(set(offsets)), 8)
                    for e, off in zip(ids, offsets):
                        start, size = self.record(layer, int(e))
                        self.assertEqual(
                            c.string_at(base.value + int(off), size), bank[start : start + size]
                        )
                for ids in ([1, 1], [256], [-1], [], list(range(9))):
                    with self.assertRaises(ValueError):
                        pool.gather(self, f.fileno(), 0, ids)

    def test_qsa_boundary(self):
        selector = Selector(np.ones(128, np.float32), np.ones(128, np.float32))
        key = np.zeros(128, np.float32)
        q = np.zeros(512, np.float32)
        for pos in range(16384):
            # For a tie, earlier complete groups win. The incomplete tail is mandatory.
            if pos not in (*range(2047, 2056), 4095, 16383) and pos >= 2055:
                # A zero-filled key array already represents these complete groups.
                selector.count += 1
                continue
            ids = selector.append(key, q, pos)
            count = pos + 1
            keep = min(2048, count // 4 * 4)
            self.assertEqual(ids.tolist(), list(range(keep)) + list(range(count // 4 * 4, count)))
        with self.assertRaises(ValueError):
            selector.append(key, q, 16384)


if __name__ == "__main__":
    unittest.main()
