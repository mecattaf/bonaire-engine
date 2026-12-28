# SPDX-License-Identifier: GPL-3.0-only
"""Qwen4 main-only expert residency informed by the router's score margin.

The fixed coefficients rank immutable cache entries. No model weights, token
choices or sampling probabilities are changed. This experiment requires the
unaltered top eight plus 256 FP32 scores per layer. Its caller must discard
the graph on any exception, as in Promote. Use one graph per sequence.
"""

from functools import partial

import numpy as np

from engines.qwen4.graph import plus
from engines.qwen4.promote import Promote
from engines.qwen4.verify_pair import PairGraph


class History:
    """One bounded predictor per layer. Features include the current visit."""

    def __init__(self):
        # Exponentially weighted counts and first two moments at both time scales.
        self.sums = np.zeros((2, 4, 256), dtype=np.float64)
        self.mass = np.zeros(2, dtype=np.float64)
        self.age = np.zeros(256, dtype=np.int32)

    def update(self, x, order):
        # IDs tied on score use ascending index, exactly as in loyal_router.
        rank = np.empty(256, dtype=np.int32)
        rank[order] = np.arange(256)
        selected = rank < 8
        self.age += 1
        self.age[selected] = 0
        margin = x - x[order[7]]
        near = np.clip(0.5 + 2.0 * margin, 0.0, 1.0)
        gap = np.clip(margin, -1.0, 0.5)
        for i, half in enumerate((8, 32)):
            decay = 2 ** (-1.0 / half)
            self.mass[i] = decay * self.mass[i] + 1
            rows = self.sums[i]
            rows *= decay
            rows[0] += selected
            rows[1] += near
            rows[2] += gap
            rows[3] += gap * gap
        short, long = self.sums
        s = short[2] / self.mass[0]
        long_mean = long[2] / self.mass[1]
        # Logistic regression for reuse within the next 48 visits. Fitted
        # only on the two development trajectories in text_lab (code, chat).
        # The square root of the odds is a monotone retention score.
        eta = (
            0.5562220801408997
            - 0.5959584024708076 * np.log1p(self.age.astype(np.float64))
            - 1.4220129470213643 / (1 + self.age)
            - 1.0591039032051535 * np.log(0.5 + short[0])
            + 0.06592290815964302 * np.log(0.5 + short[1])
            + 0.515952343374398 * np.log(0.5 + long[0])
            + 1.004570629678324 * np.log(0.5 + long[1])
            - 5.531685364505925 * long_mean
            - 0.20093479641937945 * (long[3] / self.mass[1] - long_mean * long_mean)
            + 4.877828647273269 * s
            + 6.167421751826245 * (short[3] / self.mass[0] - s * s)
            + 0.20547827118033588 * gap
            + 0.2773291235409808 * selected
            - 0.47980250115704715 * (np.minimum(rank, 24) / 24)
        )
        return np.exp(0.5 * eta)


class Predict(Promote):
    """Observe exactly one full route immediately before each gather."""

    def __init__(self, d, stride, count, label, *, host):
        super().__init__(d, stride, count, label, host=host, half_life=8)
        self.histories = {}
        self.pending = None
        self.keys = np.zeros(len(self.owner), dtype=np.int32)

    def observe(self, layer, logits):
        if self.pending is not None or type(layer) is not int or not 0 <= layer < 40:
            raise ValueError("unexpected router observation")
        x = np.asarray(logits)
        if x.shape != (256,) or x.dtype != np.dtype("<f4") or not np.isfinite(x).all():
            raise ValueError("invalid router logits")
        order = np.argsort(-x, kind="stable")
        self.pending = layer, x.astype(np.float64), order

    def assign(self, layer, ids):
        if self.pending is None or self.pending[0] != layer:
            raise ValueError("no matching observation")
        _, x, order = self.pending
        chosen = np.asarray(ids)
        if chosen.dtype.kind not in "iu" or not np.array_equal(chosen, order[:8]):
            raise ValueError("selected experts differ from observed router")
        self.pending = None
        if layer not in self.histories:
            if len(self.histories) >= 20:
                raise ValueError("more than twenty layers in one stride")
            self.histories[layer] = History()
        base = layer * 256
        self.score[base : base + 256] = self.histories[layer].update(x, order)
        self.step += 1
        keys = [(layer, int(e)) for e in ids]
        current = [self.table.get(key) for key in keys]
        hits = [s for s in current if s is not None]
        self.used[hits] = self.step
        misses = [i for i, s in enumerate(current) if s is None]
        count = self.filled
        slots = list(range(count, min(len(self.owner), count + len(misses))))
        self.filled += len(slots)
        remaining = len(misses) - len(slots)
        if remaining:
            candidate = np.flatnonzero(self.used[:count] != self.step)
            ages = self.step - self.used[candidate]
            priority = self.score[self.keys[candidate]] * (1 + 0.3 * ((ages % 20) / 19.0 - 0.5))
            # When a host hit already has to be uploaded, prefer freeing a
            # device slot for it among otherwise similarly valued records.
            if any(self.mapped[s] is None for s in hits):
                mapped = np.fromiter((s is not None for s in self.mapped), dtype=bool)
                priority[mapped[candidate]] *= 0.9
            victims = np.lexsort((self.used[candidate], priority))[:remaining]
            slots.extend(candidate[victims].tolist())
        for i, s in zip(misses, slots, strict=True):
            old = self.owner[s]
            if old is not None:
                del self.table[old]
            self.owner[s] = keys[i]
            self.table[keys[i]] = s
            self.used[s] = self.step
            self.keys[s] = base + keys[i][1]
        result = [(self.table[key], current[i] is None) for i, key in enumerate(keys)]
        for s, _ in result:
            self.value[s] = self.score[self.keys[s]]
        return result


class PredictGraph(PairGraph):
    """Exact main-only HIP lab. Known prompt pairs and scalar feedback only."""

    def __init__(self, d, file, layout, capacity=480, *, host=552):
        super().__init__(d, file, layout, capacity, pool=partial(Predict, host=host))

    # Keep one 1060-byte record so resolving a layer costs just one ordered
    # readback. The kernel arguments remain three disjoint GPU addresses.
    FIELDS = {"logits": (0, 256), "ids": (256, 8), "valid": (264, 1)}

    def buf(self, k, elements):
        if k not in self.FIELDS:
            return super().buf(k, elements)
        start, width = self.FIELDS[k]
        if elements != width:
            raise ValueError("unexpected route shape")
        return plus(super().buf("route record", 265), start * 4)

    def read_route(self, layer):
        words = self.d.read((self.label, "route record"), "<u4")
        if words.shape != (265,) or words[264] != 1:
            raise ValueError("invalid router output")
        bank = self.pool[self.layout.stride[layer]]
        bank.observe(layer, words[:256].view("<f4"))
        return words[256:264]
