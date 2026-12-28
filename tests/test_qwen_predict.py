# SPDX-License-Identifier: GPL-3.0-only
"""Weight-free checks for Qwen4 main graph return prediction."""

import ctypes as c
import tempfile
import unittest

import numpy as np

from engines.qwen4.predict import History, Predict, PredictGraph
from unittest.mock import Mock
from tests.test_qwen4 import Device
from engines.qwen4.pack import Layout


class PredictTest(unittest.TestCase):
    stride = {layer: 32 for layer in range(40)}
    expert = Layout.expert

    def record(self, layer, expert):
        return (256 * layer + expert) * 32, 32

    def pool(self, count=17, host=24):
        return Predict(Device(), 32, count, "probe", host=host)

    def test_single_route_record(self):
        graph = object.__new__(PredictGraph)
        graph.layout = self
        graph.label = "probe"
        bank = Mock()
        graph.pool = {32: bank}
        graph.d = Mock()
        graph.d.buffer.return_value = c.c_void_p(4096)
        for key, width, offset in (("logits", 256, 0), ("ids", 8, 1024), ("valid", 1, 1056)):
            self.assertEqual(graph.buf(key, width).value, 4096 + offset)
            graph.d.buffer.assert_called_with(("probe", "route record"), 1060)
            with self.assertRaises(ValueError):
                graph.buf(key, width + 1)
        record = np.zeros(265, dtype="<u4")
        scores = np.arange(256, dtype="<f4")
        record[:256] = scores.view("<u4")
        record[256:264] = np.arange(255, 247, -1)
        record[264] = 1
        graph.d.read.return_value = record
        np.testing.assert_array_equal(graph.read_route(2), np.arange(255, 247, -1))
        graph.d.read.assert_called_once_with(("probe", "route record"), "<u4")
        bank.observe.assert_called_once()
        self.assertEqual(bank.observe.call_args.args[0], 2)
        np.testing.assert_array_equal(bank.observe.call_args.args[1], scores)
        record[264] = 0
        for bad in (record, record[:-1]):
            graph.d.read.return_value = bad
            with self.assertRaises(ValueError):
                graph.read_route(2)
        bank.observe.assert_called_once()

    def test_strict_admission(self):
        pool = self.pool()
        x = np.zeros(256, "<f4")
        for layer, logits in (
            (-1, x),
            (40, x),
            (0, x[:255]),
            (1, x.reshape(16, 16)),
            (2, x.astype("<f8")),
            (2, np.full(256, np.inf, "<f4")),
            (3, np.full(256, np.nan, "<f4")),
        ):
            with self.assertRaises(ValueError):
                pool.observe(layer, logits)
        with self.assertRaises(ValueError):
            pool.assign(0, range(8))
        pool.observe(0, x)
        with self.assertRaises(ValueError):
            pool.observe(0, x)
        for layer, ids in (
            (1, range(8)),
            (0, list(range(7))),
            (0, list(range(1, 9))),
            (0, list(range(7)) + [0]),
            (0, list(range(7)) + [7.0]),
            (0, list(reversed(range(8)))),
        ):
            with self.assertRaises(ValueError):
                pool.assign(layer, ids)
        self.assertEqual(len(pool.table), 0)
        self.assertEqual(pool.step, 0)
        # Exact ties pick ascending expert IDs. Observe took a copy.
        x[100] = 2
        pool.assign(0, np.arange(8, dtype="<u4"))
        with self.assertRaises(ValueError):
            pool.assign(0, range(8))
        self.assertEqual(pool.step, 1)

    def test_full_context_decay(self):
        history = History()
        x = np.zeros(256, np.float64)
        x[0] = 1e38
        x[1] = -1e38
        order = np.argsort(-x, kind="stable")
        for _ in range(16384):
            scores = history.update(x, order)
        self.assertTrue(np.all(np.isfinite(scores)))
        self.assertTrue(np.all(scores > 0))
        self.assertEqual(history.age[0], 0)
        self.assertEqual(history.age[1], 16384)
        self.assertEqual(history.age[order[7]], 0)
        self.assertEqual(history.age[order[8]], 16384)
        self.assertEqual(history.sums.nbytes, 16384)

    def test_slot_ownership_and_evict(self):
        rng = np.random.default_rng(20261228)
        bank = rng.bytes(40 * 256 * 32)
        with tempfile.TemporaryFile() as f:
            f.write(bank)
            f.flush()
            for count, host in ((8, 8), (9, 8), (17, 24), (480, 552)):
                pool = self.pool(count, host)
                for pos in range(1600):
                    layer = pos % 20
                    x = rng.normal(size=256).astype("<f4")
                    x[:16] += 1.75
                    if pos % 11 == 0:
                        x.fill(0)
                    chosen = np.argsort(-x, kind="stable")[:8]
                    pool.observe(layer, x)
                    base, offsets = pool.gather(self, f.fileno(), layer, chosen)
                    self.assertEqual(len(set(offsets)), 8)
                    self.assertLessEqual(len(pool.host), host)
                    self.assertEqual(len(pool.table), pool.filled)
                    for e, off in zip(chosen, offsets, strict=True):
                        start, size = self.record(layer, int(e))
                        self.assertEqual(
                            c.string_at(base.value + int(off), size), bank[start : start + size]
                        )
                self.assertEqual(len(pool.histories), 20)
                self.assertEqual(
                    sorted(s for s in pool.mapped if s is not None), list(range(count - 8))
                )
                pool.observe(20, x)
                with self.assertRaises(ValueError):
                    pool.assign(20, chosen)


if __name__ == "__main__":
    unittest.main()
