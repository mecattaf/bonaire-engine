"""Qwen4-35B-A3B text-only sparse attention for the Pack of Pups trace.

Equations follow HF Transformers qwen4_moe at 0012fdd57534259b2415c32ae0b7430bdf6bc4ea
(Apache-2.0). Each cache belongs to one contiguous, unpadded sequence.
"""
import numpy as np

from engines.loyal.plan import CONTEXT

WIDTH, HEADS, GROUP, BUDGET = 128, 4, 4, 2048
MAX_IDS = BUDGET + GROUP - 1
# Match the donor's FP32 power followed by a separate FP32 reciprocal.
_INV_FREQ = 1 / (1e7 ** (np.arange(32) / 32)).astype(np.float32)


def _prepare(raw, weight, positions):
    """Normalize each 128-column row and rotate its first 64 channels."""
    variance = (raw * raw).mean(axis=-1, keepdims=True)
    x = raw * (1 / np.sqrt(variance + 1e-6)) * (1 + weight)
    angles = np.asarray(positions, dtype=np.float32)[:, None, None] * _INV_FREQ
    c, s = np.cos(angles), np.sin(angles)
    a, b = x[..., :32], x[..., 32:64]
    return np.concatenate((a*c-b*s, b*c+a*s, x[..., 64:]), axis=-1)


def append_keys(raw, weight, cache, start):
    """Retain projected keys until four are ready. Each complete group
    contributes one rotated FP32 index key. The main K and V are unchanged.
    """
    raw = np.asarray(raw, dtype=np.float32)
    weight = np.asarray(weight, dtype=np.float32)
    if (raw.ndim != 2 or raw.shape[1] != WIDTH or not len(raw)
            or weight.shape != (WIDTH,) or start < 0 or start + len(raw) > CONTEXT
            or not np.isfinite(raw).all() or not np.isfinite(weight).all()):
        raise ValueError('invalid Pups index keys or context')
    groups, rem = divmod(start, GROUP)
    keys = cache.get('index_k', np.empty((0, WIDTH), dtype=np.float32))
    tail = cache.get('index_tail', np.empty((0, WIDTH), dtype=np.float32))
    if (keys.shape != (groups, WIDTH) or keys.dtype != np.float32
            or tail.shape != (rem, WIDTH) or tail.dtype != np.float32):
        raise ValueError('index history does not match KV history')
    buf = np.concatenate((tail, raw)) if rem else raw
    span = len(buf) // GROUP * GROUP
    if span:
        mean = buf[:span].reshape(-1, GROUP, WIDTH).mean(axis=1)
        pos = np.arange(start-rem, start-rem+span, GROUP)
        pooled = _prepare(mean[:, None], weight, pos)[:, 0]
        if not np.isfinite(pooled).all():
            raise ValueError('nonfinite pooled keys')
        keys = np.concatenate((keys, pooled)) if groups else pooled
    cache['index_k'] = keys
    cache['index_tail'] = buf[span:].copy()
    return keys


def select_ids(query, keys, count):
    """Return unique KV positions in causal order, through position count-1.

    A score tie is resolved by earlier group ID. PyTorch topk has no
    guaranteed order on ties. The incomplete group never competes for slots.
    """
    if (not 1 <= count <= CONTEXT or keys.ndim != 2 or keys.shape[1] != WIDTH
            or len(keys) < count // GROUP or query.shape != (HEADS, WIDTH)):
        raise ValueError('invalid Qwen4 index history')
    if count <= MAX_IDS:
        return np.arange(count, dtype=np.int32)
    groups = count // GROUP
    # The current prefill may already contain future groups. Mask them by
    # truncation before scoring. The logits are accumulated in FP32.
    dots = query.astype(np.float32, copy=False) @ keys[:groups].astype(np.float32, copy=False).T
    scores = np.maximum(dots, 0).sum(axis=0) / np.float32(WIDTH**0.5)
    if not np.isfinite(scores).all():
        raise ValueError('nonfinite index scores')
    selected = np.argsort(-scores, kind='stable')[:BUDGET//GROUP]
    ids = np.sort(selected)[:, None] * GROUP + np.arange(GROUP)
    return np.concatenate((ids.ravel(), np.arange(groups * GROUP, count))).astype(np.int32)


def _attend(q, k, v, start):
    """Share each KV head across its eight queries. Bound score tiles."""
    q = q.reshape(len(q), 2, 8, 256)
    # Keep the original trace's physical [query, key, head] score
    # layout so the causal softmax has the same FP32 reduction order.
    scores = np.einsum('iabd,jad->ijab', q, k, order='C') / 16
    if len(q) > 1:
        scores[np.triu(np.ones((len(q), len(k)), dtype=bool), start+1)] = -np.inf
    weights = np.exp(scores - scores.max(1, keepdims=True))
    weights /= weights.sum(1, keepdims=True)
    return np.einsum('ijab,jad->iabd', weights, v).reshape(len(q), 16, 256)


def attention_values(x, get, cache, start, q):
    """Consume main FP16 K/V already appended by loyal_trace.attention.

    Returns the 16 attended values before the output gate and projection.
    """
    n = len(x)
    end = start+n
    if (not n or start < 0 or end > CONTEXT or q.shape != (n, 16, 256)
            or any(cache[name].shape != (end, 2, 256) or cache[name].dtype != np.float16
                   for name in ('k', 'v'))):
        raise ValueError('invalid attention history')
    w = get('indexer.index_qk_proj.weight')
    if w.shape != ((HEADS + 1) * WIDTH, 2048):
        raise ValueError('unexpected indexer projection')
    keys = append_keys(x @ w[HEADS*WIDTH:].T, get('indexer.k_layernorm.weight'), cache, start)
    # The first 512 groups and any unfinished group are all selected. Only
    # the subsequent queries need the indexer query projection and ranking.
    dense = min(n, max(0, MAX_IDS-start))
    out = np.empty_like(q)
    if dense:
        k, v = (cache[name][:start+dense].astype(np.float32) for name in ('k', 'v'))
        for i in range(0, dense, 64):
            j = min(i+64, dense)
            out[i:j] = _attend(q[i:j], k[:start+j], v[:start+j], start+i)
    if dense < n:
        raw = (x[dense:] @ w[:HEADS*WIDTH].T).reshape(-1, HEADS, WIDTH)
        query = _prepare(raw, get('indexer.q_layernorm.weight'), np.arange(start+dense, end))
        for i, row in enumerate(query, dense):
            ids = select_ids(row, keys, start+i+1)
            k, v = (cache[name][ids].astype(np.float32) for name in ('k', 'v'))
            out[i:i+1] = _attend(q[i:i+1], k, v, 0)
    return out
