"""Small text-only staging oracle for Pack of Pups, pinned short prompts.

Equations follow HF Transformers qwen4_moe at 0012fdd57534259b2415c32ae0b7430bdf6bc4ea
(Apache-2.0) and Loyal's unpack.py. No padding, vision, sampling or MTP.
Run on the compute host. Routes characterize this implementation only.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from engines.loyal.plan import report, CONTEXT
from references.loyal_index import attention_values
from engines.loyal.prepare import verify
from references.loyal import _bf16

BASE = 'model.language_model.'
EOS = 248044


def sigmoid(x):
    return np.exp(-np.logaddexp(0, -x))


def silu(x):
    return x * sigmoid(x)


def softmax(x):
    p = np.exp(x - x.max(-1, keepdims=True))
    return p / p.sum(-1, keepdims=True)


def norm(x, weight):
    return x * (1 + weight) / np.sqrt((x * x).mean(-1, keepdims=True) + 1e-6)


def causal(x, filt, dilation=1, cache=None):
    n = len(x)
    if cache is not None:
        if 'tail' in cache:
            x = np.concatenate((cache['tail'], x))
        cache['tail'] = x[-(filt.shape[-1]-1)*dilation:].copy()
    y = np.zeros_like(x)
    for i, w in enumerate(filt[:, 0, ::-1].T):
        shift = i * dilation
        if shift < len(x):
            y[shift:] += x[:len(x)-shift] * w
    return silu(y[-n:])


def ngram_ids(tokens, mult, sizes, offsets):
    out = []
    prev, older = EOS, EOS
    for tok in tokens:
        terms = np.array([tok, prev, older], dtype=np.int64) * mult
        pair = terms[0] ^ terms[1]
        mixed = np.repeat([pair, pair ^ terms[2]], 8)
        out.append(mixed % sizes + offsets)
        prev, older = (EOS, EOS) if tok == EOS else (tok, prev)
    return np.stack(out)


class Dense:
    def __init__(self, source):
        self.source = source
        self.meta = json.loads((source / 'pack.json').read_bytes())
        self.tensors = {}
        for file in ('shared', 'small', 'embeddings'):
            path = source / (file + '.safetensors')
            buf = np.memmap(path, 'u1', 'r')
            with path.open('rb') as f:
                table = json.loads(f.read(int.from_bytes(f.read(8), 'little')))
                for key, desc in table.items():
                    kind = {'U8': 'u1', 'F16': '<f2', 'BF16': '<u2', 'I64': '<i8'}[desc['dtype']]
                    self.tensors[key] = np.ndarray(buffer=buf, dtype=kind, offset=f.tell() + desc['data_offsets'][0],
                                                  shape=tuple(desc['shape']))

    def get(self, key, rows=slice(None)):
        if key in self.tensors:
            raw = self.tensors[key]
            if raw.dtype == np.int64:
                return np.asarray(raw)
            return (raw.astype(np.uint32) << 16).view(np.float32)
        width = self.meta['shapes'][key][1]
        codes = self.tensors[key + '.q'].reshape(-1, width)[rows]
        scale = self.tensors[key + '.s'].reshape(-1, width // 128)[rows]
        vec = codes.astype(np.float32).reshape(-1, 128) - 127
        vec *= np.maximum(scale.astype(np.float32).reshape(-1, 1), 1e-8)
        return _bf16(vec).reshape(-1, width)

    def lookup(self, ids):
        rows, width = self.meta['lookup_shape']
        trit_end = (rows * width + 4) // 5
        digits = (np.arange(243)[:, None] // (1, 3, 9, 27, 81) % 3 - 1).astype(np.float32)
        out = np.empty((ids.size, width), dtype=np.float32)
        # Read only requested rows. Trit planes have no padding at row boundaries.
        for shard in np.unique(ids // rows):
            key = BASE + f'layers.1.ple.ple_embedding.ngram_embedding.shard_{shard}.weight'
            raw = np.memmap(self.source / self.meta['lookup'][key], 'u1', 'r')
            scales = raw[trit_end:].view('<f2')
            for i in np.flatnonzero(ids.ravel() // rows == shard):
                row = ids.ravel()[i] % rows
                begin, phase = divmod(row * width, 5)
                codes = raw[begin:begin + (phase + width + 4) // 5]
                out[i] = digits[codes].ravel()[phase:phase+width] * max(float(scales[row]), 1e-8)
        return _bf16(out).reshape(len(ids), -1)


def ple(dense, prefix, x, tokens, cache):
    history = cache.get('tokens', []) + tokens
    cache['tokens'] = history[-2:]
    def get(key):
        return dense.get(prefix + 'ple.' + key)
    ids = ngram_ids(history, *(get('ple_embedding.' + k) for k in
                              ('layer_multipliers', 'ngram_heads_vocab_sizes', 'ngram_heads_offsets')))
    emb = dense.lookup(ids[-len(tokens):])
    key = norm((emb @ get('key_proj.weight').T).reshape(x.shape), get('norm_key.weight').reshape(4, -1))
    value = emb @ get('value_proj.weight').T
    query = norm(x, get('norm_query.weight').reshape(4, -1))
    gate = (key * query).sum(-1, keepdims=True) / np.float32(2048**0.5)
    gate = np.sign(gate) * np.sqrt(np.maximum(np.abs(gate), 1e-6))
    v = sigmoid(gate) * value[:, None]
    z = norm(v, get('norm_conv.weight').reshape(4, -1))
    return v + causal(z.reshape(len(x), -1), get('conv1d.weight'), 3, cache).reshape(x.shape)


def mix(dense, prefix, x, final=False):
    def weight(name):
        return dense.get(prefix + name + '.weight')
    h = norm(x, weight('hc_norm').reshape(4, -1)).reshape(len(x), -1)
    w = silu((h @ weight('input_mix_weight_down').T) / 4)
    blend = (sigmoid(w @ weight('input_mix_weight_up').T) * h).reshape(x.shape).mean(1)
    if final:
        return blend
    inject = 2 * sigmoid((h @ weight('block_inject_weight').T) / 4)
    return blend, inject[:, :, None]


def delta(x, get, cache):
    qkv = causal(x @ get('in_proj_qkv.weight').T, get('conv1d.weight'), cache=cache)
    q, k, v = np.split(qkv.reshape(len(x), -1, 128), [16, 32], axis=1)
    def unit(t):
        return np.repeat(t / np.sqrt((t*t).sum(-1, keepdims=True) + 1e-6), 2, axis=1)
    q, k = unit(q) / np.float32(128**0.5), unit(k)
    a = x @ get('in_proj_a.weight').T + get('dt_bias')
    decay = np.exp(-np.exp(get('A_log')) * np.logaddexp(0, a))
    beta = sigmoid(x @ get('in_proj_b.weight').T)
    if 'state' not in cache:
        cache['state'] = np.zeros((32, 128, 128), dtype=np.float32)
    state = cache['state']
    y = np.empty_like(v)
    for i in range(len(x)):
        state *= decay[i, :, None, None]
        diff = v[i] - np.einsum('hkv,hk->hv', state, k[i])
        state += k[i, :, :, None] * (beta[i, :, None] * diff)[:, None, :]
        y[i] = np.einsum('hkv,hk->hv', state, q[i])
    y = y * get('norm.weight') / np.sqrt((y*y).mean(-1, keepdims=True) + 1e-6)
    z = sigmoid(x @ get('in_proj_z.weight').T)
    return (y.reshape(z.shape) * z) @ get('out_proj.weight').T


def attention(x, get, cache):
    n = len(x)
    start = len(cache['k']) if 'k' in cache else 0
    if start + n > CONTEXT:
        raise ValueError('context exceeded')
    angles = np.arange(start, start + n, dtype=np.float32)[:, None, None] * 1e7 ** (-np.arange(32, dtype=np.float32) / 32)
    c, s = np.cos(angles), np.sin(angles)
    def rope(t):
        a, b = t[..., :32], t[..., 32:64]
        return np.concatenate([a*c-b*s, a*s+b*c, t[..., 64:]], axis=-1)
    q, gate = np.split((x @ get('q_proj.weight').T).reshape(n, 16, 512), 2, axis=-1)
    q = rope(norm(q, get('q_norm.weight')))
    k = rope(norm((x @ get('k_proj.weight').T).reshape(n, 2, 256), get('k_norm.weight')))
    v = (x @ get('v_proj.weight').T).reshape(n, 2, 256)
    for name, vec in (('k', k), ('v', v)):
        part = vec.astype(np.float16)
        cache[name] = np.concatenate((cache[name], part)) if start else part
    y = attention_values(x, get, cache, start, q) * sigmoid(gate)
    return y.reshape(n, -1) @ get('o_proj.weight').T


def trace(dense, routed, tokens, cache=None, router_tail=None, capture=None):
    """Append one unpadded chunk. A caller-owned cache belongs to one sequence.

    Optional capture receives the last token's residual after each layer and
    finally its full logits. No snapshots are retained in the normal path.
    """
    if cache is None:
        cache = {}
    if not 1 <= len(tokens) <= CONTEXT - cache.get('length', 0) or any(type(t) != int or not 0 <= t < 248320 for t in tokens):
        raise ValueError('expected 1..16384 unpadded vocabulary IDs')
    x = np.repeat(dense.get(BASE + 'embed_tokens.weight', tokens)[:, None], 4, axis=1)
    routes = []
    for layer in range(40):
        prefix = BASE + f'layers.{layer}.'
        if layer == 1:
            x += ple(dense, prefix, x, tokens, cache.setdefault('ple', {}))
        h, inject = mix(dense, prefix + 'attn_hyper_connection.', x)
        if layer % 4 == 3:
            y = attention(h, lambda k: dense.get(prefix + 'self_attn.' + k), cache.setdefault(layer, {}))
        else:
            y = delta(h, lambda k: dense.get(prefix + 'linear_attn.' + k), cache.setdefault(layer, {}))
        x += inject * y[:, None]
        h, inject = mix(dense, prefix + 'mlp_hyper_connection.', x)
        def mlp(k):
            return dense.get(prefix + 'mlp.' + k + '.weight')
        logits = h @ mlp('gate').T
        if router_tail is not None:
            router_tail.append(logits[-1].copy())
        ids = np.argsort(-logits, axis=-1, stable=True)[:, :8]
        weights = softmax(np.take_along_axis(logits, ids, axis=1))
        routes.append(ids)
        shared = silu(h @ mlp('shared_expert.gate_proj').T) * (h @ mlp('shared_expert.up_proj').T)
        y = (shared @ mlp('shared_expert.down_proj').T) * sigmoid(h @ mlp('shared_expert_gate').T)
        y += routed(layer, h, ids, weights)
        x += inject * y[:, None]
        if not np.isfinite(x).all():
            raise ValueError(f'nonfinite activations at layer {layer}')
        if capture is not None:
            capture.append(x[-1].copy())
    last = mix(dense, BASE + 'hyper_connection_mixer.', x[-1:], final=True)[0]
    scores = np.concatenate([dense.get('lm_head.weight', slice(i, i + 4096)) @ last
                             for i in range(0, 248320, 4096)])
    if not np.isfinite(scores).all():
        raise ValueError('nonfinite logits')
    if capture is not None:
        capture.append(scores.copy())
    cache['length'] = cache.get('length', 0) + len(tokens)
    return np.stack(routes, axis=1).tolist(), np.argsort(-scores)[:5].tolist()


def main():
    from references.loyal_kernel.routed import Routed
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('cache', type=Path)
    p.add_argument('tokens', type=Path, help='JSON array of integer token IDs')
    p.add_argument('output', type=Path)
    p.add_argument('--router-tail', type=Path, help='save final-position router logits as FP32 NPY')
    args = p.parse_args()
    tokens = json.loads(args.tokens.read_bytes())
    verify(args.source)
    tail = [] if args.router_tail else None
    routes, top = trace(Dense(args.source), Routed(args.cache), tokens, router_tail=tail)
    if args.router_tail:
        with args.router_tail.open('xb') as f:
            np.save(f, np.stack(tail))
    stats = report(routes, args.source)
    stats.update(prompt_ids=tokens, final_top5=top, scope_trace='Strix short-prompt CPU oracle, FP32 activations')
    with args.output.open('x') as f:
        for route in routes:
            f.write(json.dumps(route, separators=(',', ':')) + '\n')
    print(json.dumps(stats, indent=2))


if __name__ == '__main__':
    main()
