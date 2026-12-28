# SPDX-License-Identifier: GPL-3.0-only
"""Retain the most frequent of the records already being uploaded to the GPU."""

import numpy as np

from engines.qwen4.graph import plus
from engines.qwen4.residency import Exclusive


class Promote(Exclusive):
    """Preserve logical eviction order. Swap placement only at a device eviction.

    This lab assumes serialized consumers and immutable weights. Failure discards
    the entire pool, just as with Exclusive. Never read a mapped weight back.
    """

    def __init__(self, *a, **kwargs):
        super().__init__(*a, **kwargs)
        self.mapped = [i if i < self.permanent else None for i in range(len(self.owner))]
        # Index bytes by logical owner. A promoted record releases its host entry.
        self.host = {}

    def gather(self, layout, fd, layer, ids):
        if layer not in layout.stride or self.stride != layout.stride[layer]:
            raise ValueError("invalid stride")
        choices = self.assign(layer, ids)
        before = {s: self.mapped[s] for s, miss in choices}
        ready = {s for s, miss in choices if not miss}
        for s, miss in choices:
            if not miss:
                continue
            # All misses replace a stale entry or fill an empty slot.
            self.host.pop(s, None)
            if self.mapped[s] is not None:
                hot = max(
                    (i for i in sorted(ready) if self.mapped[i] is None),
                    key=lambda i: self.value[i],
                    default=None,
                )
                if hot is not None and self.value[hot] > self.value[s]:
                    self.mapped[hot], self.mapped[s] = self.mapped[s], None
                    self.counters["promotions"] += 1
            # A prior miss is eligible too, since its upload is mandatory.
            ready.add(s)
        offsets = np.zeros(8, "<u4")
        # Transfer host hits first so promotions release their old host locations.
        for i in sorted(range(len(choices)), key=lambda k: choices[k][1]):
            s, miss = choices[i]
            loc = self.mapped[s]
            offsets[i] = (self.permanent + i if loc is None else loc) * self.stride
            if miss:
                data = layout.expert(fd, layer, int(ids[i]))
                self.counters["misses"] += 1
                self.counters["bytes"] += self.stride
            elif before[s] is None:
                data = self.host[s]
                self.counters["host_hits"] += 1
            else:
                if loc != before[s]:
                    raise ValueError("lost device hit")
                self.counters["device_hits"] += 1
                continue
            if loc is None:
                self.host[s] = data
            else:
                self.host.pop(s, None)
            if len(data) != self.stride or len(self.host) > len(self.owner) - self.permanent:
                raise ValueError("capacity exceeded")
            src = np.frombuffer(data, "u1")
            self.device.hip.call(
                "hipMemcpy",
                plus(self.data, int(offsets[i])),
                src.ctypes.data,
                self.stride,
                1,
            )
            self.counters["upload_bytes"] += self.stride
        if len(set(offsets[: len(choices)])) != len(choices):
            raise ValueError("slot alias")
        return self.data, self.device.write("expert offsets", offsets)


class Mixed(Promote):
    """Experimental victim ranking for 20-layer pools in the main graph.

    A second decayed count remembers sustained demand. A small cycle-dependent
    multiplier breaks near ties. Neither score feeds the router or the logits.
    The cycle is only a heuristic during paired prompt consumption.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.long_score = np.zeros_like(self.score)
        self.long_weight = 1.0
        self.keys = np.zeros(len(self.owner), np.int32)

    def assign(self, layer, ids):
        weight = self.weight
        if self.step % 20 == 0:
            self.long_weight *= 2.0 ** (1 / 128)
            weight *= self.factor
        # All active slots are scored before selecting victims. Referenced
        # slots will be pinned by the inherited assignment implementation.
        old = self.keys[: self.filled]
        phase = (self.step + 1 - self.used[: self.filled]) % 20
        self.value[: self.filled] = (
            self.score[old] + (0.02 * weight / self.long_weight) * self.long_score[old]
        ) * (1 + 0.25 * (phase / 19.0 - 0.5))
        choices = super().assign(layer, ids)
        for (slot, _), expert in zip(choices, ids, strict=True):
            i = int(expert) + 256 * layer
            self.keys[slot] = i
            self.long_score[i] += self.long_weight
            self.value[slot] += (0.02 * self.weight / self.long_weight) * self.long_score[i]
        return choices
