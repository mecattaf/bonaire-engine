# SPDX-License-Identifier: GPL-3.0-only
"""Read-only, Strix numerical probe for a single pinned Qwen4 recurrence bridge.

Equations from jasontitus/loopedqwen-next (MIT), 00fbcb878cb99119cfd39672d380fdee4a91664e.
No donor imports, model graph, logits, sequence state or inference.
"""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

import numpy as np


REVISION = "1574631bdf25566d969a65292cc41234da4228c8"
CONFIG = "9eb222e64ec11f3c52f11962a92b28f6b812ffbcda0e265eb9c8c91c91082ab7"
WEIGHTS = "c1c81ce74de1d82389cdc172cbd4ff01404f2877853b45532389dcbdbb0f54cc"
MIXERS = (15, 19, 23, 27)
SHAPE = (4, 2048)
WIDTH = 8192
EPS = 1e-6


def require(test, reason):
    if not test:
        raise ValueError(reason)


def pinned(path, size, expected):
    with path.open("rb") as f:
        data = f.read(size+1)
    require(len(data) == size and sha256(data).hexdigest() == expected, "unverified bridge artifact")
    return data


def schema():
    shapes = {}

    def gate(prefix, base, slot):
        shapes[prefix+base] = SHAPE
        for suffix in ("_pass", "_rem"):
            shapes[prefix+slot+suffix] = (7, *SHAPE)

    w = "workspace_entry."
    gate(w, "g_state_base", "g_state")
    gate(w, "g_mix_base", "g_mix")
    for n in ("norm_a", "norm_s"):
        shapes[w+n+".weight"] = SHAPE
    shapes[w+"entry_a"] = (128, 2*WIDTH)
    shapes[w+"entry_b"] = (WIDTH, 128)
    for layer in MIXERS:
        k = f"cross_pass_mixers.{layer}."
        gate(k, "gamma", "gamma")
        gate(k, "delta_kappa", "dkappa")
        shapes[k+"norm.weight"] = SHAPE
        shapes[k+"mix_a"] = (128, WIDTH)
        shapes[k+"mix_b"] = (WIDTH, 128)
    return shapes


def slots(p, total):
    require(type(p) is int and type(total) is int and total in (2, 3) and 1 <= p < total,
            "only trained extra passes are supported")
    return p-1, total-1-p


def rms(x):
    return np.sqrt(np.mean(x*x, axis=-1, keepdims=True)+EPS)


def match(x, ref):
    return x*(rms(ref)/rms(x))


def norm(x, weight):
    return x*(1/rms(x))*(1+weight)


def project(x, a, b):
    return ((x @ a.T) @ b.T).reshape(*x.shape[:-1], *SHAPE)


def validate(x, previous):
    require(isinstance(x, np.ndarray) and isinstance(previous, np.ndarray)
            and x.shape == previous.shape and x.shape[-2:] == SHAPE and x.size
            and x.dtype == previous.dtype == np.float32
            and np.isfinite(x).all() and np.isfinite(previous).all(), "invalid 4-stream state")


class Bridge:
    @classmethod
    def load(cls, config_path, weights_path):
        from safetensors.numpy import load

        meta = json.loads(pinned(config_path, 1277, CONFIG))
        require(meta["sha256"] == WEIGHTS, "bridge metadata mismatch")
        return cls(load(pinned(weights_path, 51253824, WEIGHTS)))

    def __init__(self, tensors):
        required = schema()
        require(required.keys() == tensors.keys(), "unexpected tensor set")
        for name, shape in required.items():
            x = tensors[name]
            require(x.dtype == np.float32 and x.shape == shape and np.isfinite(x).all(),
                    "wrong tensor layout or values")
            x.flags.writeable = False
        self.tensors = dict(tensors)

    def gate(self, base, slot, p, total):
        i, j = slots(p, total)
        w = self.tensors
        return np.tanh(w[base]+w[slot+"_pass"][i]+w[slot+"_rem"][j])

    def entry(self, anchor, previous, p, total):
        """Re-enter layer 12 with the prelude anchor and previous post-27 state."""
        validate(anchor, previous)
        k = "workspace_entry."
        gs = self.gate(k+"g_state_base", k+"g_state", p, total)
        gm = self.gate(k+"g_mix_base", k+"g_mix", p, total)
        w = self.tensors
        with np.errstate(over="raise", divide="raise", invalid="raise"):
            s = norm(previous, w[k+"norm_s.weight"])
            a = norm(anchor, w[k+"norm_a.weight"])
            shape = (*a.shape[:-2], WIDTH)
            x = np.concatenate((s.reshape(shape), a.reshape(shape)), axis=-1)
            delta = project(x, w[k+"entry_a"], w[k+"entry_b"])
            return anchor + gs*(match(s, anchor)-anchor) + gm*match(delta, anchor)

    def mix(self, layer, current, previous, p, total):
        """Immediately before the indicated attention block, using the same previous exit."""
        require(type(layer) is int and layer in MIXERS, "unknown mixer")
        validate(current, previous)
        k = f"cross_pass_mixers.{layer}."
        g = self.gate(k+"gamma", k+"gamma", p, total)
        dk = self.gate(k+"delta_kappa", k+"dkappa", p, total)
        w = self.tensors
        with np.errstate(over="raise", divide="raise", invalid="raise"):
            x = norm(previous, w[k+"norm.weight"]).reshape(*previous.shape[:-2], WIDTH)
            delta = project(x, w[k+"mix_a"], w[k+"mix_b"])
            return current + dk*current + g*match(delta, current)


def reference(w, current, previous, p, total, layer):
    """Independent single-position FP64 calculation, accumulating projections by stream."""
    x = current.astype(np.float64)
    old = previous.astype(np.float64)
    key = "workspace_entry." if layer is None else f"cross_pass_mixers.{layer}."

    def gate(base, stem):
        return np.tanh(w[key+base].astype(np.float64)
                       + w[key+stem+"_rem"][total-p-1] + w[key+stem+"_pass"][p-1])

    def length(v):
        return (np.dot(v, v)/len(v)+1e-6)**.5

    def normalized(v, label):
        return np.stack([row/length(row)*(1.+weight.astype(np.float64))
                         for row, weight in zip(v, w[key+label+".weight"], strict=True)])

    def adapt(u, name):
        a = w[key+name+"_a"].astype(np.float64)
        latent = np.zeros(128)
        for i, block in enumerate(u):
            latent += np.einsum("ij,j->i", a[:, i*2048:(i+1)*2048], block)
        b = w[key+name+"_b"].astype(np.float64).reshape(4, 2048, 128)
        raw = np.einsum("ijk,k->ij", b, latent)
        return np.stack([z*length(t)/length(z) for z, t in zip(raw, x, strict=True)])

    if layer is None:
        s = normalized(old, "norm_s")
        carried = np.stack([row*length(t)/length(row) for row, t in zip(s, x, strict=True)])
        state = gate("g_state_base", "g_state")
        delta = adapt([*s, *normalized(x, "norm_a")], "entry")
        return (1-state)*x+state*carried+gate("g_mix_base", "g_mix")*delta
    delta = adapt(normalized(old, "norm"), "mix")
    return (1+gate("delta_kappa", "dkappa"))*x+gate("gamma", "gamma")*delta


def synthetic():
    # Deterministic fixtures with different stream magnitudes and a zero stream.
    idx = np.arange(2*WIDTH).reshape(2, *SHAPE)
    scale = np.array([.125, .5, 1, 4], dtype=np.float32)[:, None]
    x = ((idx*13 % 97)-48).astype(np.float32)/32*scale
    previous = ((idx*7 % 89)-44).astype(np.float32)/32*scale[::-1]
    previous[1, 2] = 0
    return x, previous


def audit(bridge):
    import safetensors

    x, previous = synthetic()
    results = []
    for total, p in ((2, 1), (3, 1), (3, 2)):
        for layer in (None, *MIXERS):
            got = (bridge.entry(x, previous, p, total) if layer is None else
                   bridge.mix(layer, x, previous, p, total))
            ref = np.stack([reference(bridge.tensors, a, b, p, total, layer)
                            for a, b in zip(x, previous, strict=True)])
            peak = float(np.abs(got-ref).max())
            require(got.dtype == np.float32 and peak < 1e-5, "FP64 reference mismatch")
            diff = float(np.linalg.norm(got.astype(np.float64)-x)/np.linalg.norm(x.astype(np.float64)))
            require(diff > 0, "inactive bridge on synthetic input")
            results.append(dict(total=total, extra_pass=p, slots=list(slots(p, total)),
                                before_layer=12 if layer is None else layer,
                                max_abs_error=peak, relative_l2_change=diff))
    tensors = bridge.tensors
    return dict(scope="Pinned FP32 bridge on two synthetic positions. Each operation tested separately. "
                      "No decoder execution, no model quality or timing claim.",
                console_qualified=False, revision=REVISION, config_sha256=CONFIG,
                weights_sha256=WEIGHTS, numpy=np.__version__, safetensors=safetensors.__version__,
                tensors=len(tensors), parameters=sum(x.size for x in tensors.values()),
                payload_bytes=sum(x.nbytes for x in tensors.values()), results=results)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for key in ("config", "weights", "output"):
        parser.add_argument(key, type=Path)
    opt = parser.parse_args()
    report = audit(Bridge.load(opt.config, opt.weights))
    with opt.output.open("x") as f:
        print(json.dumps(report, indent=2, allow_nan=False), file=f)
