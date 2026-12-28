# SPDX-License-Identifier: GPL-3.0-only
"""Qwen4Exp recurrent attention with four-stream residuals.

Semantic donors: ggml-org/llama.cpp e07f2c6c (MIT) src/models/qwen4exp.cpp,
src/models/models.h and ggml/src/ggml-cpu/ops.cpp. Native order is the
published GGUF order. Inputs to reference() are mathematical tensors, while
launch() expects verified, already-mapped device pointers. No networking.
"""

import ctypes as c
import math
import os

import numpy as np

from references.kquant_codec import decode
from engines.common.local_files import require_regular_local


# GGUF dimensions are fastest-first. A model's header must be authenticated
# before constructing the inventory. No conversion of packed tensors on GPU.
LAYOUT = {
    "hc_attn_norm": ((8192,), "F32"),
    "hc_attn_down_inject": ((8192, 260), "BF16"),
    "hc_attn_up": ((256, 8192), "BF16"),
    "attn_qkv_gate": ((2048, 12288), None),
    "ssm_beta_alpha": ((2048, 64), "BF16"),
    "ssm_a": ((32,), "F32"),
    "ssm_dt.bias": ((32,), "F32"),
    "ssm_conv1d": ((4, 8192), "F32"),
    "ssm_norm": ((128,), "F32"),
    "ssm_out": ((4096, 2048), "Q4_K"),
}
BLOCKS = {"Q4_K": (256, 144), "Q6_K": (256, 210), "F32": (1, 4), "BF16": (1, 2)}
PROBES = {
    "norm": 8192,
    "lo": 260,
    "up": 8192,
    "blend": 2048,
    "qkvz": 12288,
    "beta_alpha": 64,
    "params": 64,
    "gated": 4096,
    "out": 2048,
}
MODULES = [
    ("loyal-graph-state", "state.cl"),
    ("loyal-graph", "projection.cl"),
    ("transfer", "transfer.cl"),
    ("kquant", "direct.cl"),
    ("qwen-recurrent", "recurrent.cl"),
]


def layout(codec):
    if codec not in ("Q4_K", "Q6_K"):
        raise ValueError("unsupported QKVZ matrix encoding")
    for key, (dims, fixed) in LAYOUT.items():
        fmt = fixed or codec
        n, size = BLOCKS[fmt]
        yield key, dims, fmt, math.prod(dims) // n * size


def read_layer(fd, table, layer):
    """Read the ten packed recurrent tensors via pread. fd is a local GGUF descriptor."""
    if type(layer) is not int or layer not in range(40) or layer % 4 == 3:
        raise ValueError("expected a main-model recurrent layer")
    prefix = f"blk.{layer}."
    codec = table[prefix + "attn_qkv_gate.weight"]["codec"]
    require_regular_local(fd)
    end = os.fstat(fd).st_size
    raw = {}
    for key, dims, fmt, size in layout(codec):
        full = prefix + key + ("" if key in ("ssm_dt.bias", "ssm_a") else ".weight")
        info = table[full]
        beg = info["absolute_offset"]
        if (
            info["name"] != full
            or tuple(info["dims"]) != dims
            or info["codec"] != fmt
            or info["bytes"] != size
            or type(beg) is not int
            or beg % 32
            or beg < 0
            or beg + size > end
        ):
            raise ValueError(f"invalid GGUF record for {full}")
        raw[key] = os.pread(fd, size, beg)
        if len(raw[key]) != size:
            raise ValueError(f"incomplete GGUF tensor {full}")
    return raw, codec


def decode_layer(raw, codec):
    """Expand only one recurrent layer for the offline double precision oracle."""
    w = {}
    for key, dims, fmt, size in layout(codec):
        data = raw[key]
        if len(data) != size:
            raise ValueError(f"wrong length for {key}")
        if fmt == "BF16":
            values = (np.frombuffer(data, "<u2").astype("<u4") << 16).view("<f4")
        elif fmt == "F32":
            values = np.frombuffer(data, "<f4")
        else:
            values = decode(data, fmt)
        w[key] = values.reshape(dims[::-1]).astype(np.float64)
    return w


def sigmoid(x):
    return np.exp(-np.logaddexp(0, -x))


def rms(x):
    return x / np.sqrt(np.mean(x * x, axis=-1, keepdims=True) + 1e-6)


def reference(w, x, state, history):
    """Return y, state [32,K,V], history [3,8192] oldest first and probes.

    x and y are [4,2048]. No inputs are overwritten. State and history may be
    kept in FP64 for cumulative drift tests. This is separate from launch().
    """
    x = np.asarray(x, dtype=np.float64)
    if x.shape != (4, 2048) or state.shape != (32, 128, 128) or history.shape != (3, 8192):
        raise ValueError("invalid recurrent input shape")
    norm = rms(x).ravel() * w["hc_attn_norm"]
    lo = w["hc_attn_down_inject"] @ norm / 4
    up = w["hc_attn_up"] @ (lo[:256] * sigmoid(lo[:256]))
    blend = (norm * sigmoid(up)).reshape(4, 2048).mean(axis=0)
    projected = w["attn_qkv_gate"] @ blend
    ba = w["ssm_beta_alpha"] @ blend
    beta = sigmoid(ba[:32])
    decay = np.exp(w["ssm_a"] * np.logaddexp(0, ba[32:] + w["ssm_dt.bias"]))

    window = np.vstack((history, projected[:8192]))
    conv = np.sum(window.T * w["ssm_conv1d"], axis=-1)
    qkv = (conv * sigmoid(conv)).reshape(64, 128)
    qkv[:32] /= np.sqrt((qkv[:32] ** 2).sum(axis=-1, keepdims=True) + 1e-6)
    q, k = (np.tile(h, (2, 1)) for h in (qkv[:16], qkv[16:32]))
    s = np.asarray(state, dtype=np.float64) * decay[:, None, None]
    error = qkv[32:] - np.einsum("hkv,hk->hv", s, k)
    s += np.einsum("hk,hv,h->hkv", k, error, beta)
    act = np.einsum("hkv,hk->hv", s, q) / math.sqrt(128)
    gated = (rms(act) * w["ssm_norm"]).ravel() * sigmoid(projected[8192:])
    out = w["ssm_out"] @ gated
    y = x + 2 * sigmoid(lo[256:, None]) * out
    probes = dict(
        norm=norm,
        lo=np.r_[lo[:256] * sigmoid(lo[:256]), lo[256:] * 4],
        up=up,
        blend=blend,
        qkvz=np.r_[qkv.ravel(), projected[8192:]],
        beta_alpha=ba,
        params=np.column_stack((decay, beta)).ravel(),
        gated=gated,
        out=out,
    )
    return y, s, window[1:], probes


def _plus(ptr, elements):
    return c.c_void_p(ptr.value + elements * 4)


def _prepare(d, w, codec, x, history, slot, row):
    p = {k: d.buffer(("qr", row, k), 4 * n) for k, n in PROBES.items()}
    project = {"Q4_K": "q4k_mv", "Q6_K": "q6k_mv"}[codec]
    d.launch("qwen4_hc_norm", 4, x, w["hc_attn_norm"], p["norm"])
    d.launch("loyal_bf16_mv", 260, w["hc_attn_down_inject"], p["norm"], p["lo"], 8192)
    d.launch("loyal_hc_silu", 1, p["lo"])
    d.launch("loyal_bf16_mv", 8192, w["hc_attn_up"], p["lo"], p["up"], 256)
    d.launch("loyal_hc_blend", 8, p["norm"], p["up"], p["blend"])
    d.launch(project, 12288, w["attn_qkv_gate"], p["blend"], p["qkvz"], 12288, 2048)
    d.launch("loyal_bf16_mv", 64, w["ssm_beta_alpha"], p["blend"], p["beta_alpha"], 2048)
    d.launch(
        "qwen4_prepare",
        64,
        p["qkvz"],
        w["ssm_conv1d"],
        history,
        slot,
        p["beta_alpha"],
        w["ssm_dt.bias"],
        w["ssm_a"],
        p["params"],
    )
    return p


def _finish(d, w, x, p):
    d.launch("qwen4_gate", 32, p["gated"], _plus(p["qkvz"], 8192), w["ssm_norm"])
    d.launch("q4k_mv", 2048, w["ssm_out"], p["gated"], p["out"], 2048, 4096)
    d.launch("loyal_residual", 32, x, _plus(p["lo"], 256), p["out"])


def launch(d, w, codec, x, state, history, slot):
    """One position. x, state [32,V,K], history [3,8192] are mutated in place.

    All pointers reference disjoint, aligned, size-checked buffers on the same
    HIP device. w points directly at packed records. slot is position % 3.
    Returned scratch pointers are valid until the next call on this Device.
    """
    if type(slot) is not int or slot not in range(3):
        raise ValueError("invalid convolution slot")
    p = _prepare(d, w, codec, x, history, slot, 0)
    d.launch("qwen4_step", 4096, p["qkvz"], p["params"], state, p["gated"])
    _finish(d, w, x, p)
    return p


def launch_pair(d, w, codec, x0, x1, state, history, slot):
    """Two known inputs. Same buffer contract as launch(). No speculative writes."""
    if type(slot) is not int or slot not in range(3) or x0.value == x1.value:
        raise ValueError("bad pair inputs")
    p = _prepare(d, w, codec, x0, history, slot, 0)
    t = _prepare(d, w, codec, x1, history, (slot + 1) % 3, 1)
    d.launch(
        "qwen4_pair",
        4096,
        p["qkvz"],
        p["params"],
        t["qkvz"],
        t["params"],
        state,
        p["gated"],
        t["gated"],
    )
    _finish(d, w, x0, p)
    _finish(d, w, x1, t)
    return p, t
