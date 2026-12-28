# SPDX-License-Identifier: GPL-3.0-only
"""Greedy decoding for the two IBM image labs with the same EOT and limits."""

from collections import Counter
import ctypes as c
from hashlib import sha256
import time
import numpy as np

BATCH = 8
LIMIT = 16384
EOS = 100257


def offset(ptr, nbytes):
    return c.c_void_p(ptr.value + nbytes)


class ImageDecode:
    def images(self, data, staged):
        # The CPU buffer remains live until prefill finishes. Staging reduces
        # GPU-visible bytes, not necessarily total shared memory consumption.
        self.features = data if staged else None
        if staged:
            self.tile = np.zeros((len(data), BATCH, data.shape[2]), dtype="<f4")
            return [self.d.buffer(("image", i), row.nbytes) for i, row in enumerate(self.tile)]
        return [self.d.write(("image", i), np.ascontiguousarray(t)) for i, t in enumerate(data)]

    def stage(self, desc, end):
        if self.features is None or end == self.nimage:
            return
        n = end - self.nimage
        active = desc[:, 1] != 0xFFFFFFFF
        if (
            not 0 < n <= BATCH
            or end > self.limit
            or not np.array_equal(desc[active, 1], np.arange(self.nimage, end))
        ):
            raise ValueError("invalid image slice")
        # No overwrite while the prior batch still consumes the same planes.
        self.d.sync()
        self.tile[:, :n] = self.features[:, self.nimage : end]
        for i, row in enumerate(self.tile):
            self.d.write(("image", i), row)
        desc[active, 1] -= self.nimage
        if end == self.limit:
            self.features = None

    def run(self, tokens, steps, width):
        if (
            not tokens
            or steps < 1
            or width not in range(1, BATCH + 1)
            or len(tokens) + steps - 1 > LIMIT
        ):
            raise ValueError("bad generation length")
        start = time.perf_counter()
        for i in range(0, len(tokens), width):
            scores = self.step(tokens[i : i + width], i + width >= len(tokens))
        first = time.perf_counter()
        if self.nimage != self.limit:
            raise ValueError("incomplete image")
        winners = []
        logits = sha256()
        latency = []
        for i in range(steps):
            token = int(np.argmax(scores))
            winners.append(token)
            logits.update(scores.tobytes())
            if token == EOS or i + 1 == steps:
                break
            t = time.perf_counter()
            scores = self.step([token])
            latency.append(time.perf_counter() - t)
        return dict(
            output=winners,
            ended=winners[-1] == EOS,
            logit_sha256=logits.hexdigest(),
            prompt=len(tokens),
            prefill_seconds=first - start,
            feedback_seconds=latency,
            positions=self.pos,
        )


def summarize(d):
    summary = Counter()
    for key, (_, n) in d.buffers.items():
        name = key[0] if isinstance(key, tuple) else key
        kind = {"weight": "weights", "norm": "weights", "k": "kv", "v": "kv", "image": "image"}.get(
            name, "activation"
        )
        if not isinstance(key, tuple):
            kind = "activation"
        summary[kind] += n
    summary["total"] = sum(summary.values())
    return dict(summary)
