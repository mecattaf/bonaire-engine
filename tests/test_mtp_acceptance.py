"""CPU source-functional MTP acceptance checks; no GPU or throughput claim."""
import ctypes
import importlib.util
import math
import os
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
NONE = 0xffffffff


def hash32(x):
    x &= NONE
    x = ((x ^ (x >> 16)) * 0x7feb352d) & NONE
    x = ((x ^ (x >> 15)) * 0x846ca68b) & NONE
    return x ^ (x >> 16)


def uniform(salt, i):
    return ctypes.c_float(ctypes.c_float(float(hash32(salt ^ i) >> 8)).value + 0.5).value / 16777216


def distribution(logits, inverse, gap):
    top = max(logits)
    if inverse == 0:
        return [float(i == logits.index(top)) for i in range(len(logits))]
    weights = [math.exp((v - top) * inverse) if v >= top - gap else 0 for v in logits]
    return [v / sum(weights) for v in weights]


def draw(weights, salt):
    # Independent categorical Gumbel-max from normalized FP64 probabilities.
    scores = [math.log(w) - math.log(-math.log(uniform(salt, i))) if w > 0 else -math.inf
              for i, w in enumerate(weights)]
    return max(range(len(scores)), key=lambda i: (scores[i], -i))


def accepted_reference(target, draft, proposed, inverse, gap, seed, stops):
    salt = hash32(seed ^ 0xACCE97ED)
    kept = 0
    for i, token in enumerate(proposed):
        p = distribution(target[i], inverse, gap)
        q = distribution(draft[i], inverse, gap)
        accept = p[token] > 0 if inverse == 0 else q[token] > 0 and uniform(salt, i) * q[token] < p[token]
        if accept:
            if token in stops:
                return kept, token, kept + 1, i + 1
            kept += 1
            continue
        if inverse == 0:
            token = target[i].index(max(target[i]))
        else:
            residual = [max(0, p[j] - (q[j] if j < len(q) else 0)) for j in range(len(p))]
            token = draw(residual, hash32(salt ^ ((0x7F4A7C15 * (i + 1)) & NONE)))
        return kept, token, kept + 1, i + 1
    p = distribution(target[len(proposed)], inverse, gap)
    token = target[len(proposed)].index(max(target[len(proposed)])) if inverse == 0 else draw(p, hash32(salt ^ 0xB0E5))
    return kept, token, kept + 1, len(proposed) + 1


class AcceptanceSource(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = os.environ.get("BONAIRE_MTP_ACCEPTANCE_SO")
        if not path:
            raise unittest.SkipTest("set BONAIRE_MTP_ACCEPTANCE_SO to the built CPU source oracle")
        cls.library = ctypes.CDLL(path)
        cls.kernel = cls.library.bnr_mtp_cpu_dispatch
        cls.kernel.argtypes = [ctypes.c_int, ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_float),
                            *([ctypes.c_uint32] * 4), *([ctypes.c_float] * 3), ctypes.POINTER(ctypes.c_uint32)]
        cls.kernel.restype = ctypes.c_int

    def dispatch(self, target, draft, proposed, inverse=0, gap=100, seed=17, stops=(), draft_only=False, theta=0.5):
        nv, nq = len(target[0]), len(draft[0])
        lt = (ctypes.c_float * sum(map(len, target)))(*sum(target, []))
        qt = (ctypes.c_float * sum(map(len, draft)))(*sum(draft, []))
        state = (ctypes.c_uint32 * 64)(*([0] * 64))
        state[1] = len(proposed)
        for i, token in enumerate(proposed):
            state[2 + i] = token
        for i in range(4):
            state[12 + i] = stops[i] if i < len(stops) else NONE
        rc = self.kernel(draft_only, lt, qt, nv, nq, 0 if draft_only else len(proposed), seed,
                      inverse, gap, theta, state)
        self.assertEqual(rc, 0)
        return list(state)

    def test_greedy_accept_reject_ties_stop_and_frontier(self):
        cases = [
            ([[0, 3, 1, 0], [1, 0, 4, 0], [0, 0, 0, 5]], [[0, 3], [0, 1]], [1, 1], ()),
            ([[3, 3, 0, 0], [0, 1, 2, 0]], [[0, 2]], [1], ()),
            ([[0, 4, 1, 0], [0, 0, 5, 0], [0, 0, 0, 6]], [[0, 4], [0, 1]], [1, 1], (1,)),
            ([[0, 4, 1, 0], [1, 0, 4, 0], [0, 0, 0, 5]], [[0, 4, 1], [1, 0, 4]], [1, 2], ()),
            ([[0, 4, 1, 0], [1, 0, 4, 0], [0, 0, 0, 5]], [[0, 4, 1], [1, 0, 4]], [1, 2], (2,)),
            ([[0, 0, 1, 5]], [[0, 0]], [], ()),
        ]
        for target, draft, proposed, stops in cases:
            with self.subTest(proposed=proposed, stops=stops):
                state = self.dispatch(target, draft, proposed, stops=stops)
                expected = accepted_reference(target, draft, proposed, 0, 100, 17, stops)
                self.assertEqual(tuple(state[i] for i in (8, 9, 10, 11)), expected)
                self.assertEqual(state[10], state[8] + 1)

    def test_stochastic_residual_truncated_vocab_seeded_draws(self):
        target = [[0.2, 1.5, -0.5, 1.0, -2, 0.7], [1.1, -0.2, 0.4, -1.2, 1.8, 0.1],
                  [-0.5, 0.1, 1.6, 0.3, 0.8, -1]]
        draft = [[1.8, 0.5, -0.1], [0.2, 1.5, 0.7]]
        for seed in range(1, 25):
            proposed = [draw(distribution(row, 1, 2.9957), hash32(seed ^ (i + 99))) for i, row in enumerate(draft)]
            state = self.dispatch(target, draft, proposed, inverse=1, gap=2.9957, seed=seed)
            expected = accepted_reference(target, draft, proposed, 1, 2.9957, seed, ())
            self.assertEqual(tuple(state[i] for i in (8, 9, 10, 11)), expected)

    def test_draft_confidence_stops_and_proposals(self):
        state = self.dispatch([[0] * 4], [[0] * 4], [], inverse=1, draft_only=True, theta=0.5)
        self.assertEqual((state[0], state[1]), (1, 0))
        state = self.dispatch([[0] * 4], [[0, 5, -1, -2]], [], inverse=1, draft_only=True, theta=0.5)
        self.assertEqual((state[0], state[1], state[2]), (0, 1, 1))

    def test_strided_non_power_of_two_rows_and_cross_lane_ties(self):
        # Actual vocabularies require many loop iterations per lane and a tail.
        target = [[-3.0] * 513, [-3.0] * 513]
        target[0][1] = target[0][257] = 4
        target[1][512] = 5
        draft = [[-2.0] * 384]
        draft[0][257] = 4
        state = self.dispatch(target, draft, [257])
        self.assertEqual(tuple(state[i] for i in (8, 9, 10, 11)), (0, 1, 1, 1))
        target[0][257] = 3
        state = self.dispatch(target, draft, [1])
        self.assertEqual(tuple(state[i] for i in (8, 9, 10, 11)), (1, 512, 2, 2))

    def test_k3_and_draft_vocabulary_tail_stochastic_draws(self):
        target = [[math.sin((i + r * 17) / 11) for i in range(513)] for r in range(4)]
        draft = [[math.cos((i + r * 19) / 13) for i in range(384)] for r in range(3)]
        tail = False
        for seed in range(11, 19):
            proposed = [draw(distribution(row, 1, 2.9957), hash32(seed ^ (r + 99))) for r, row in enumerate(draft)]
            state = self.dispatch(target, draft, proposed, inverse=1, gap=2.9957, seed=seed)
            expected = accepted_reference(target, draft, proposed, 1, 2.9957, seed, ())
            self.assertEqual(tuple(state[i] for i in (8, 9, 10, 11)), expected)
            tail |= state[9] >= 384
        self.assertTrue(tail)

    def test_malformed_proposal_refused_before_shader_access(self):
        target = (ctypes.c_float * 8)(*range(8))
        draft = (ctypes.c_float * 2)(0, 1)
        state = (ctypes.c_uint32 * 64)()
        state[1], state[2] = 1, 2  # Invalid index in two-row draft vocabulary.
        self.assertEqual(self.kernel(0, target, draft, 4, 2, 1, 7, 0, 100, 0.5, state), 10)


class AcceptanceDistribution(unittest.TestCase):
    def test_exact_residual_identity_including_tail_and_min_p(self):
        for gap in (0.5, 2.9957, 100):
            p = distribution([0.3, 1.2, -0.5, 0.8, 1.5, -3], 1, gap)
            q = distribution([1.5, -0.1, 0.8], 1, gap) + [0] * 3
            accepted = [min(a, b) for a, b in zip(p, q)]
            residual = [max(0, a - b) for a, b in zip(p, q)]
            rejected_mass = 1 - sum(accepted)
            recovered = [a + rejected_mass * r / sum(residual) for a, r in zip(accepted, residual)]
            for expected, observed in zip(p, recovered):
                self.assertAlmostEqual(expected, observed, places=14)
            # Wrong raw-target fallback after a rejection changes this distribution.
            wrong = [a + rejected_mass * b for a, b in zip(accepted, p)]
            if sum(accepted) > 0:
                self.assertGreater(max(abs(a - b) for a, b in zip(p, wrong)), 0.01)

    def test_source_pins_and_named_extraction(self):
        spec = importlib.util.spec_from_file_location("mtp_oracle_builder", ROOT / "references/mtp/build_oracle.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        source = module.shader_cpu_source()
        self.assertIn("void spec_accept(", source)
        self.assertIn("void draft_sample(", source)
        self.assertNotIn("void conv_commit(", source)
        self.assertIn("static float pq[2];", source)


if __name__ == "__main__":
    unittest.main()
