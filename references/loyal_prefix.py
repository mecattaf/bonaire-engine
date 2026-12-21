"""In-process, exact-token Pups checkpoints for the Strix CPU reference.

Only trusted snapshots made by this instance are candidates. Never deserialize
a prompt or tensor from another process. Every restore builds a new trace cache.
"""
from dataclasses import dataclass, field
import hashlib
import json
from math import prod

import numpy as np

from engines.loyal.plan import CONTEXT, LAYERS, REVISION
from references.loyal_trace import trace


def _chunks(chunks):
    parts = tuple(tuple(chunk) for chunk in chunks)
    if (not parts or any(not part for part in parts)
            or sum(map(len, parts)) > CONTEXT
            or any(type(t) != int or not 0 <= t < 248320 for part in parts for t in part)):
        raise ValueError('expected nonempty Pups input chunks within the context limit')
    return parts


def _layout(n):
    """Trace tensor order. The exact token prefix also supplies lexical history."""
    yield 'ple', 'tail', np.float32, (min(n, 9), 8192)
    for layer in range(LAYERS):
        if layer % 4 == 3:
            yield layer, 'k', np.float16, (n, 2, 256)
            yield layer, 'v', np.float16, (n, 2, 256)
            yield layer, 'index_k', np.float32, (n // 4, 128)
            yield layer, 'index_tail', np.float32, (n % 4, 128)
        else:
            yield layer, 'state', np.float32, (32, 128, 128)
            yield layer, 'tail', np.float32, (min(n, 3), 8192)


def state_bytes(n):
    if type(n) != int or not 1 <= n <= CONTEXT:
        raise ValueError('invalid prefix length')
    sizes = dict(recurrent=0, conv=0, ple=0, kv=0, index=0, pending=0)
    for key, name, dtype, shape in _layout(n):
        plane = 'ple' if key == 'ple' else {
            'state': 'recurrent', 'tail': 'conv', 'k': 'kv', 'v': 'kv',
            'index_k': 'index', 'index_tail': 'pending',
        }[name]
        sizes[plane] += prod(shape) * np.dtype(dtype).itemsize
    return sizes


def _seal(profile, chunks, tensors):
    h = hashlib.sha256(json.dumps((profile, chunks), separators=(',', ':')).encode())
    for data in tensors:
        h.update(data)
    return h.digest()


@dataclass(frozen=True)
class Snapshot:
    owner: object
    profile: tuple
    chunks: tuple = field(repr=False)
    tensors: tuple = field(repr=False)
    seal: bytes

    @property
    def length(self):
        return sum(map(len, self.chunks))

    @classmethod
    def capture(cls, owner, profile, chunks, cache):
        ids = [t for part in chunks for t in part]
        n = len(ids)
        if (set(cache) != {'ple', 'length', *range(LAYERS)}
                or cache['length'] != n or cache['ple'].get('tokens') != ids[-2:]):
            raise ValueError('incomplete or stale prefix')
        expected = {'ple': {'tokens'}}
        data = []
        for layer, name, dtype, shape in _layout(n):
            x = cache[layer].get(name)
            if (not isinstance(x, np.ndarray) or x.dtype != dtype or x.shape != shape
                    or not np.isfinite(x).all()):
                raise ValueError(f'invalid prefix tensor {layer}.{name}')
            expected.setdefault(layer, set()).add(name)
            data.append(x.tobytes())
        if any(set(cache[key]) != names for key, names in expected.items()):
            raise ValueError('unexpected trace state')
        return cls(owner, profile, chunks, tuple(data), _seal(profile, chunks, data))

    def restore(self):
        if self.seal != _seal(self.profile, self.chunks, self.tensors):
            raise ValueError('prefix integrity failure')
        ids = [t for part in self.chunks for t in part]
        cache = {'length': len(ids), 'ple': {'tokens': ids[-2:]}}
        for spec, raw in zip(_layout(len(ids)), self.tensors, strict=True):
            layer, name, dtype, shape = spec
            if type(raw) != bytes:
                raise ValueError('mutable prefix tensor')
            x = np.frombuffer(raw, dtype).reshape(shape)
            # Only DeltaNet state is changed in place. The other arrays are
            # read-only until trace concatenates or replaces them on append.
            cache.setdefault(layer, {})[name] = x.copy() if name == 'state' else x
        return cache


@dataclass
class Result:
    skipped: int
    routes: list
    top: list
    capture: list
    snapshot: Snapshot | None


class PrefixLab:
    """One verified dense/routed pair and one immutable execution environment."""

    def __init__(self, dense, routed):
        self._dense = dense
        self._routed = routed
        self._owner = object()

    def run(self, chunks, *, template, execution, candidates=(), save=False):
        if not all(type(s) == str and s for s in (template, execution)):
            raise ValueError('template and execution identities are required')
        profile = (REVISION, template, execution)
        parts = _chunks(chunks)
        # Compare actual token IDs and chunk boundaries. Always execute the
        # final chunk because the checkpoint holds no logits or sampler state.
        hit = max((s for s in candidates if s.owner is self._owner and s.profile == profile
                   and 0 < len(s.chunks) < len(parts) and s.chunks == parts[:len(s.chunks)]),
                  key=lambda s: len(s.chunks), default=None)
        cache = hit.restore() if hit else {}
        start = len(hit.chunks) if hit else 0
        routes, capture = [], []
        for i in range(start, len(parts)):
            route, top = trace(self._dense, self._routed, list(parts[i]), cache,
                               capture=capture if i == len(parts) - 1 else None)
            routes.extend(route)
        saved = Snapshot.capture(self._owner, profile, parts, cache) if save else None
        return Result(hit.length if hit else 0, routes, top, capture, saved)
