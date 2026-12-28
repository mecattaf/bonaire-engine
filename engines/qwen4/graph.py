# SPDX-License-Identifier: GPL-3.0-only
"""Indexed Qwen4Exp main graph. Serialized HIP comparison lab, no console submissions."""

from collections import Counter, OrderedDict
import ctypes as c

import numpy as np

from engines.qwen4 import qwen_recurrent
from references.loyal_gpu.index import tiled
from references.loyal_index import CONTEXT, MAX_IDS, select_ids
from references.loyal_trace import ngram_ids
from references.kquant_codec import decode

MODULES = [
    ("loyal-graph-state", "state.cl"),
    ("grouped", "grouped.cl"),
    ("transfer", "transfer.cl"),
    ("loyal-router", "router.cl"),
    ("loyal-graph", "projection.cl"),
    ("loyal-activation", "activation.cl"),
    ("qwen35", "basics.cl"),
    ("loyal-graph-index", "index.cl"),
    ("qwen-recurrent", "recurrent.cl"),
    ("qwen-attention", "attention.cl"),
]
MULT = np.array([23703573157769, 20109073645365, 8052911324071], dtype=np.int64)
SIZES = np.array(
    [
        10000019,
        10000079,
        10000103,
        10000121,
        10000139,
        10000141,
        10000169,
        10000189,
        10000223,
        10000229,
        10000247,
        10000253,
        10000261,
        10000271,
        10000303,
        10000339,
    ]
)
OFFSETS = np.cumsum(SIZES) - SIZES
FREQ = (1e7 ** (-np.arange(32) / 32)).astype(np.float32)
HEAD = "output.weight"
EMBED = "token_embd.weight"
PLE = "per_layer_token_embd.weight"


def plus(ptr, nbytes):
    return c.c_void_p(ptr.value + nbytes)


def norm_rotate(rows, weight, position):
    """Folded GGUF gamma. A pooled key uses the first position of its group."""
    norm = rows / np.sqrt((rows * rows).mean(-1, keepdims=True) + np.float32(1e-6))
    result = norm * weight
    angle = FREQ * np.float32(position)
    c, s = np.cos(angle), np.sin(angle)
    a, b = result[..., :32].copy(), result[..., 32:64].copy()
    result[..., :32] = a * c - b * s
    result[..., 32:64] = b * c + a * s
    return result


class Selector:
    def __init__(self, q, k):
        self.q = q
        self.k = k
        self.keys = np.zeros((CONTEXT // 4, 128), np.float32)
        self.tail = np.zeros((4, 128), np.float32)
        self.count = 0

    def append(self, raw_k, query, pos):
        if pos != self.count or pos >= CONTEXT or not np.isfinite(raw_k).all():
            raise ValueError("bad index position or key")
        self.tail[pos % 4] = raw_k
        if pos % 4 == 3:
            self.keys[pos // 4] = norm_rotate(self.tail.mean(0), self.k, pos - 3)
        self.count += 1
        if self.count <= MAX_IDS:
            return np.arange(self.count, dtype="<u2")
        q = norm_rotate(query.reshape(4, 128), self.q, pos)
        return select_ids(q, self.keys, self.count).astype("<u2")


class Pool:
    """One bounded pool per stride. Pin hits before allocating slots for misses."""

    def __init__(self, d, stride, count, label):
        if not 8 <= count <= 1024:
            raise ValueError("require 8..1024 slots per stride")
        self.device = d
        self.stride = stride
        self.count = count
        self.data = d.buffer(("experts", label, stride), count * stride)
        self.table = OrderedDict()
        self.counters = Counter()

    def gather(self, layout, fd, layer, ids):
        keys = [(layer, int(e)) for e in ids]
        if (
            len(set(keys)) != len(keys)
            or not 1 <= len(keys) <= 8
            or layout.stride[layer] != self.stride
        ):
            raise ValueError("invalid route shape or stride")
        spans = [layout.record(*key) for key in keys]
        for key in keys:
            if key in self.table:
                self.table.move_to_end(key)
        offsets = []
        for key, (start, size) in zip(keys, spans, strict=True):
            if key in self.table:
                offset = self.table[key]
                self.counters["hits"] += 1
            else:
                buf = layout.expert(fd, *key)
                if len(self.table) == self.count:
                    _, offset = self.table.popitem(last=False)
                else:
                    offset = len(self.table) * size
                src = np.frombuffer(buf, dtype=np.uint8)
                self.device.hip.call("hipMemcpy", plus(self.data, offset), src.ctypes.data, size, 1)
                self.table[key] = offset
                self.counters["misses"] += 1
                self.counters["bytes"] += size
            offsets.append(offset)
        return self.data, self.device.write(
            "expert offsets", np.array(offsets + [0] * (8 - len(offsets)), "<u4")
        )


class Graph:
    """Verified immutable package, one text sequence. Keep GGUF weights packed."""

    def __init__(
        self, d, file, layout, capacity=32, *, label="main", shared_output=None, pool=Pool
    ):
        self.d = d
        self.label = label
        self.fd = file.fileno()
        self.layout = layout
        self.pos = 0
        self.history = []
        self.table = layout.tensors
        self.pool = {n: pool(d, n, capacity, label) for n in set(layout.stride.values())}
        self.weights = {}
        self.index = {}
        self.x = d.buffer((label, "x"), 8192 * 4)
        self.index_norm = {}
        for k in layout.dense:
            if k in (PLE, EMBED):
                continue
            if k == HEAD and shared_output is not None:
                # The two pinned, verified packages have byte-identical output matrices.
                self.weights[k] = shared_output
                continue
            data = layout.weight(self.fd, k)
            if ".indexer." in k and k.endswith("_norm.weight"):
                self.index_norm[k] = np.frombuffer(data, dtype="<f4")
                continue
            self.weights[k] = d.buffer((label, k), len(data), np.frombuffer(data, dtype="u1"))
        self.recurrent = {}
        for layer in layout.pin.layers:
            prefix = f"blk.{layer}."
            if prefix + "attn_qkv_gate.weight" in self.table:
                w = {}
                codec = self.table[prefix + "attn_qkv_gate.weight"]["codec"]
                for key, dims, fmt, n in qwen_recurrent.layout(codec):
                    k = prefix + key + ("" if key in ("ssm_a", "ssm_dt.bias") else ".weight")
                    t = self.table[k]
                    if t["codec"] != fmt or tuple(t["dims"]) != dims or t["bytes"] != n:
                        raise ValueError(k)
                    w[key] = self.weights[k]
                self.recurrent[layer] = (w, codec)
            elif prefix + "indexer.q_norm.weight" in self.index_norm:
                self.index[layer] = Selector(
                    *(self.index_norm[prefix + "indexer." + a + "_norm.weight"] for a in ("q", "k"))
                )

    def buf(self, k, elements):
        return self.d.buffer((self.label, k), elements * 4)

    def mv(self, name, x, dst):
        t = self.table[name]
        cols, *dims = t["dims"]
        rows = dims[0] if dims else 1
        if len(dims) > 1:
            raise ValueError("use expert layer for a stack")
        out = self.buf(dst, rows)
        w = self.weights[name]
        if t["codec"] == "BF16":
            self.d.launch("loyal_bf16_mv", rows, w, x, out, cols)
        else:
            func = {"Q4_K": "q4k_mv", "Q6_K": "q6k_mv", "F32": "f32_gate"}[t["codec"]]
            self.d.launch(func, rows, w, x, out, rows, cols)
        return out

    def block(self, prefix, final=False):
        norm = self.buf("norm", 8192)
        h = self.buf("blend", 2048)
        self.d.launch("qwen4_hc_norm", 4, self.x, self.weights[prefix + "norm.weight"], norm)
        down = self.mv(
            prefix + ("down.weight" if final else "down_inject.weight"),
            norm,
            "head lo" if final else "lo",
        )
        self.d.launch("loyal_hc_silu", 1, down)
        up = self.mv(prefix + "up.weight", down, "up")
        self.d.launch("loyal_hc_blend", 8, norm, up, h)
        return h, None if final else plus(down, 256 * 4)

    def embedding(self, token):
        if type(token) is not int or not 0 <= token < 248320:
            raise ValueError("invalid token")
        row = self.layout.row(self.fd, EMBED, token)
        return decode(row, "Q4_K").ravel()

    def ple_packet(self):
        ids = ngram_ids(self.history, MULT, SIZES, OFFSETS)[-1]
        return b"".join(self.layout.row(self.fd, PLE, int(row)) for row in ids)

    def ple(self):
        d = self.d
        data = self.ple_packet()
        packet = d.write("packet", np.frombuffer(data, dtype="u1"))
        emb = self.buf("engram", 2048)
        d.launch("qwen4_ple_q5", 16, packet, emb)
        prefix = "blk.1.ple_"
        key = self.mv(prefix + "key.weight", emb, "ple key")
        value = self.mv(prefix + "value.weight", emb, "ple value")

        def norm(name, vec):
            out = self.buf(("ple", name), 8192)
            d.launch(
                "qwen4_hc_norm", 4, vec, self.weights[prefix + "norm_" + name + ".weight"], out
            )
            return out

        v = self.buf("v ple", 8192)
        d.launch("loyal_ple_gate", 4, norm("key", key), norm("query", self.x), value, v)
        z = norm("conv", v)
        history = self.buf("ple history", 9 * 8192)
        d.launch(
            "loyal_conv",
            32,
            z,
            self.weights[prefix + "conv1d.weight"],
            history,
            (self.pos % 3) * 3 + (self.pos // 3) % 3,
        )
        d.launch("loyal_ple_add", 32, self.x, v, z)

    def attention(self, layer, cs):
        p = f"blk.{layer}."
        d = self.d
        h, inject = self.block(p + "hc_attn_")
        qg, k, v = [self.mv(p + "attn_" + a + ".weight", h, "attn " + a) for a in ("q", "k", "v")]
        q = self.buf("query", 4096)
        kv = [d.buffer((self.label, layer, a), CONTEXT * 512 * 2) for a in ("keys", "values")]
        y = self.buf("attended", 4096)
        d.launch(
            "qwen4_prepare_qkv",
            18,
            qg,
            k,
            v,
            self.weights[p + "attn_q_norm.weight"],
            self.weights[p + "attn_k_norm.weight"],
            cs,
            q,
            *kv,
            self.pos,
        )
        if layer in self.index:
            self.mv(p + "indexer.k_proj.weight", h, "index key")
            if self.pos >= MAX_IDS:
                self.mv(p + "indexer.q_proj.weight", h, "index query")
                raw_q = d.read((self.label, "index query"))
            else:
                raw_q = None
            raw_k = d.read((self.label, "index key"))
            ids = self.index[layer].append(raw_k, raw_q, self.pos)
            tiled(d, q, *kv, qg, y, ids, self.pos + 1)
        elif layer == 40:
            scores = self.buf("draft scores", 16 * CONTEXT)
            d.launch("loyal_attention_score", 16 * (self.pos + 1), q, kv[0], scores, self.pos + 1)
            d.launch("loyal_attention_mix", 16, scores, kv[1], qg, y, self.pos + 1)
        else:
            raise ValueError("missing QSA index")
        out = self.mv(p + "attn_output.weight", y, "attn output")
        d.launch("loyal_residual", 32, self.x, inject, out)

    def select(self, layer, ids, prob):
        return ids, prob

    def read_route(self, layer):
        d = self.d
        actual = d.read((self.label, "ids"), "<u4")
        if d.read((self.label, "valid"), "<u4")[0] != 1:
            raise ValueError("invalid router output")
        return actual

    def ffn(self, layer):
        prefix = f"blk.{layer}."
        h, inject = self.block(prefix + "hc_ffn_")
        d = self.d

        def mv(name, vec, out):
            return self.mv(prefix + "ffn_" + name + ".weight", vec, out)

        logits = mv("gate_inp", h, "logits")
        ids = self.buf("ids", 8)
        prob = self.buf("prob", 8)
        valid = self.buf("valid", 1)
        d.launch("loyal_router", 1, logits, ids, prob, valid)
        gate = mv("gate_shexp", h, "sg")
        val = mv("up_shexp", h, "su")
        sh = self.buf("sh", 512)
        d.launch("loyal_shared_mul", 2, gate, val, sh)
        shared = mv("down_shexp", sh, "shared")
        scale = mv("gate_inp_shexp", h, "scale")
        actual = self.read_route(layer)
        stride = self.layout.stride[layer]
        chosen, prob = self.select(layer, actual, prob)
        n = len(chosen)
        bank, offsets = self.pool[stride].gather(self.layout, self.fd, layer, chosen)
        gu = self.buf("gu", 8192)
        mid = self.buf("mid", 4096)
        down = self.buf("down", 16384)
        routed = self.buf("routed", 2048)
        d.launch("qwen4_gate_up8", 1024 * n, bank, offsets, h, gu)
        d.launch("loyal_silu_up", 2 * n, gu, mid)
        symbol = {1769472: "qwen4_down4_8", 2039808: "qwen4_down6_8"}[stride]
        d.launch(symbol, 2048 * n, bank, offsets, mid, down)
        if n == 8:
            d.launch("loyal_mix", 8, down, prob, routed)
        else:
            d.launch("qwen4_mix_subset", 8, down, prob, routed, n)
        d.launch("loyal_mlp_add", 8, self.x, inject, shared, scale, routed)
        return actual.astype("u1")

    def cs(self):
        a = FREQ * np.float32(self.pos)
        return self.d.write("cos sin", np.concatenate((np.cos(a), np.sin(a))))

    def head(self):
        h, _ = self.block("output_hc_", final=True)
        self.mv(HEAD, h, "scores")
        scores = self.d.read((self.label, "scores"))
        if scores.shape != (248320,) or not np.isfinite(scores).all():
            raise ValueError("invalid logits")
        return scores

    def append(self, token, *, capture=False, head=True):
        if self.pos >= CONTEXT or self.label != "main":
            raise ValueError("invalid main step")
        d = self.d
        d.write((self.label, "x"), np.tile(self.embedding(token), 4))
        self.history = self.history[-2:] + [token]
        cs = self.cs()
        routes, saved = [], {}
        for layer in range(40):
            if layer == 1:
                self.ple()
            if layer in self.recurrent:
                w, codec = self.recurrent[layer]
                state = self.buf(("delta", layer), 32 * 128 * 128)
                history = self.buf(("conv", layer), 3 * 8192)
                qwen_recurrent.launch(d, w, codec, self.x, state, history, self.pos % 3)
                if capture and layer == 0:
                    saved["linear_attn_out-0"] = d.read(("qr", 0, "out"))
            else:
                self.attention(layer, cs)
            routes.append(self.ffn(layer))
            if capture:
                saved[f"l_last-{layer}"] = d.read((self.label, "x"))
        scores = self.head() if head else None
        self.pos += 1
        return np.stack(routes), scores, saved
