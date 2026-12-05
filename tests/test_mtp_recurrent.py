"""Pinned-source MTP recurrent verification/commit semantics, CPU workgroups only.

The named donor arithmetic bodies are shared only through their original source;
ordinary prefix functions are the independent non-speculative control. Host rsq
is explicitly 1/sqrtf, so this is not GPU fast-math or model-logit proof.
"""
import ctypes as C
import math
import os
import unittest

F = C.c_float
P = C.POINTER(F)
NONE = 0xffffffff


def floats(values):
    values = list(values)
    return (F * len(values))(*values)


def bits(values):
    return bytes(values)


class RecurrentSource(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = os.environ.get("BONAIRE_MTP_ACCEPTANCE_SO")
        if not path:
            raise unittest.SkipTest("set BONAIRE_MTP_ACCEPTANCE_SO to built CPU source oracle")
        cls.lib = C.CDLL(path)
        cls.delta = cls.lib.bnr_mtp_cpu_delta
        cls.delta.argtypes = [C.c_int, P, P, P, P, P, P, C.c_uint, C.c_uint, C.c_uint, C.c_uint]
        cls.delta.restype = C.c_int
        cls.conv = cls.lib.bnr_mtp_cpu_conv
        cls.conv.argtypes = [C.c_int, P, P, P, C.c_uint, C.c_uint, C.c_uint, P]
        cls.conv.restype = C.c_int
        cls.commit = cls.lib.bnr_mtp_cpu_conv_commit
        cls.commit.argtypes = [P, P, C.c_uint, C.c_uint, C.c_uint]
        cls.commit.restype = C.c_int

    def test_conv_verify_preserves_state_and_commit_matches_every_prefix(self):
        # Includes a tail over one workgroup and untouched columns after n.
        for n in (17, 257):
            stride = n + 3
            weights = floats(math.sin(i * 0.13) * 0.3 for i in range(4 * n))
            for rows in range(1, 5):
                x = floats(math.cos(i * 0.07) * 0.8 for i in range(rows * stride))
                for nonzero in (False, True):
                    initial = floats(math.sin(i * 0.19) * 0.2 if nonzero else 0 for i in range(3 * n))
                    verify, ordinary = floats(x), floats(x)
                    state, full = floats(initial), floats(initial)
                    raw = floats([-99] * (rows * n))
                    self.assertEqual(self.conv(1, verify, weights, state, n, stride, rows, raw), 0)
                    self.assertEqual(bits(state), bits(initial))
                    self.assertEqual(self.conv(0, ordinary, weights, full, n, stride, rows, None), 0)
                    self.assertEqual(bits(verify), bits(ordinary))
                    for r in range(rows):
                        self.assertEqual(list(raw[r * n:(r + 1) * n]), list(x[r * stride:r * stride + n]))
                    for count in range(rows + 1):
                        with self.subTest(n=n, rows=rows, nonzero=nonzero, count=count):
                            committed, expected = floats(initial), floats(initial)
                            prefix_x = floats(x)
                            self.assertEqual(self.commit(committed, raw, n, rows, count), 0)
                            self.assertEqual(self.conv(0, prefix_x, weights, expected, n, stride, count, None), 0)
                            self.assertEqual(bits(committed), bits(expected))
                            # Independent negative control: wrongly committing every
                            # proposed token must differ when a shorter prefix is kept.
                            if count < rows:
                                self.assertNotEqual(bits(committed), bits(full))

    def test_delta_verify_outputs_match_and_never_mutate_persistent_state(self):
        stride = 518
        A, dt = floats([-0.15]), floats([0.3])
        gw = floats(0.7 + math.sin(i * 0.11) * 0.2 for i in range(128))
        for rows in range(1, 5):
            x = floats(math.sin(i * 0.031) * 0.7 + math.cos(i * 0.017) * 0.2 for i in range(rows * stride))
            for r in range(rows):
                x[r * stride + 513] = 21.5 if r & 1 else -0.8
            for nonzero in (False, True):
                initial = floats(math.sin(i * 0.023) * 0.03 if nonzero else 0 for i in range(128 * 128))
                state, full = floats(initial), floats(initial)
                verify_out, ordinary_out = floats([-19] * (rows * 128)), floats([-19] * (rows * 128))
                self.assertEqual(self.delta(1, x, A, dt, state, gw, verify_out, stride, rows, NONE, 0), 0)
                self.assertEqual(bits(state), bits(initial))
                self.assertEqual(self.delta(0, x, A, dt, full, gw, ordinary_out, stride, rows, NONE, 1), 0)
                self.assertEqual(bits(verify_out), bits(ordinary_out))
                for count in range(rows + 1):
                    with self.subTest(rows=rows, nonzero=nonzero, count=count):
                        committed, expected = floats(initial), floats(initial)
                        prefix_out = floats([-19] * max(1, count * 128))
                        self.assertEqual(self.delta(1, x, A, dt, committed, gw, None, stride, rows, count, 1), 0)
                        self.assertEqual(self.delta(0, x, A, dt, expected, gw, prefix_out, stride, count, NONE, 1), 0)
                        self.assertEqual(bits(committed), bits(expected))
                        if count < rows:
                            self.assertNotEqual(bits(committed), bits(full))

    def test_zero_count_is_noop_and_malformed_geometry_refused(self):
        x, A, dt, gw = floats([0] * 514), floats([-0.1]), floats([0]), floats([1] * 128)
        state = floats([0] * (128 * 128))
        saved = bits(state)
        self.assertEqual(self.delta(1, x, A, dt, state, gw, None, 514, 0, 0, 1), 0)
        self.assertEqual(bits(state), saved)
        for stride, rows, count, store in ((513, 1, 1, 1), (1025, 1, 1, 1), (514, 5, 1, 1),
                                           (514, 1, 2, 1), (514, 1, 1, 2)):
            self.assertEqual(self.delta(1, x, A, dt, state, gw, None, stride, rows, count, store), 10)
        weights, convstate, raw = floats([1] * 16), floats([0] * 12), floats([0] * 4)
        self.assertEqual(self.conv(1, x, weights, convstate, 4, 3, 1, raw), 10)
        self.assertEqual(self.conv(1, x, weights, convstate, 4, 514, 5, raw), 10)
        self.assertEqual(self.commit(convstate, raw, 4, 1, 2), 10)
        x[0] = math.nan
        self.assertEqual(self.delta(1, x, A, dt, state, gw, None, 514, 1, 1, 1), 10)


if __name__ == "__main__":
    unittest.main()
