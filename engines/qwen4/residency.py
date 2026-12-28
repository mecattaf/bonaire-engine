# SPDX-License-Identifier: GPL-3.0-only
"""Bounded expert residency. A slot in host RAM OR a permanent device slot.

Eight transient device slots per stride hold ephemeral copies of host hits.
No readback, no model changes. Lifetime assumes serialized layers: route IDs
of the next call are read only after the previous GPU consumer has retired.
"""

from collections import Counter

import numpy as np

from engines.qwen4.graph import plus


class Exclusive:
    def __init__(self, d, stride, count, label, *, host, half_life):
        if not (8 <= count <= 1024 and 8 <= host <= 2048 and 1 <= half_life <= 256):
            raise ValueError("bad cache configuration")
        self.device = d
        self.stride = stride
        self.data = d.buffer(("experts", label, stride), count * stride)
        self.permanent = count - 8
        self.host = [None] * host
        self.table = {}
        self.counters = Counter()
        self.owner = [None] * (self.permanent + host)
        self.step = 0
        self.factor = 2.0 ** (1.0 / half_life)
        self.weight = 1.0
        self.score = np.zeros(41 * 256, np.float64)
        self.value = np.zeros(len(self.owner), np.float64)
        self.used = np.full(len(self.owner), -1, np.int32)
        self.filled = 0

    def assign(self, layer, ids):
        keys = [(layer, int(e)) for e in ids]
        if not 0 <= layer <= 40 or len(set(keys)) != len(keys) or not 1 <= len(keys) <= 8:
            raise ValueError("bad route")
        if any(not 0 <= e < 256 for _, e in keys):
            raise ValueError("bad expert")
        # 20 layers of each stride in the main GGUF. Use only past requests.
        if self.step % 20 == 0:
            self.weight *= self.factor
            if self.weight > 1e50:
                self.score /= self.weight
                self.value /= self.weight
                self.weight = 1.0
        self.step += 1
        scores = []
        misses = []
        for key in keys:
            i = layer * 256 + key[1]
            self.score[i] += self.weight
            scores.append(self.score[i])
            if key in self.table:
                slot = self.table[key]
                self.used[slot] = self.step
                self.value[slot] = self.score[i]
            else:
                misses.append(len(scores) - 1)
        available = list(range(self.filled, min(len(self.owner), self.filled + len(misses))))
        self.filled += len(available)
        need = len(misses) - len(available)
        if need:
            mask = (self.used != self.step) & (self.used >= 0)
            victim = np.flatnonzero(mask)
            order = np.lexsort((self.used[victim], self.value[victim]))
            available.extend(victim[order[:need]].tolist())
        for i, slot in zip(misses, available, strict=True):
            old = self.owner[slot]
            if old is not None:
                del self.table[old]
            self.owner[slot] = keys[i]
            self.table[keys[i]] = slot
            self.used[slot] = self.step
            self.value[slot] = scores[i]
        return [(self.table[key], i in misses) for i, key in enumerate(keys)]

    def gather(self, layout, fd, layer, ids):
        if layer not in layout.stride or self.stride != layout.stride[layer]:
            raise ValueError("mixed record types")
        spans = [layout.record(layer, int(e)) for e in ids]
        offsets = np.zeros(8, "<u4")
        for i, (slot, miss) in enumerate(self.assign(layer, ids)):
            start, size = spans[i]
            on_device = slot < self.permanent
            offsets[i] = (slot if on_device else self.permanent + i) * size
            if miss:
                self.counters["misses"] += 1
                self.counters["bytes"] += size
                data = layout.expert(fd, layer, int(ids[i]))
                if not on_device:
                    self.host[slot - self.permanent] = data
            elif on_device:
                self.counters["device_hits"] += 1
                continue
            else:
                self.counters["host_hits"] += 1
                data = self.host[slot - self.permanent]
            if len(data) != size:
                raise ValueError("bad cached length")
            src = np.frombuffer(data, "u1")
            self.device.hip.call(
                "hipMemcpy", plus(self.data, int(offsets[i])), src.ctypes.data, size, 1
            )
            self.counters["upload_bytes"] += size
        return self.data, self.device.write("expert offsets", offsets)
