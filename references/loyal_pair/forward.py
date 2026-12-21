# SPDX-License-Identifier: GPL-3.0-only
"""Matched Qwen and Loyal text prefill diagnostic. No GPU, sampling, vision or MTP."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import mmap
import os
from pathlib import Path
import resource
import time

import numpy as np

from engines.loyal.prepare import verify, REVISION
from references.loyal_kernel.routed import Routed
from references.loyal_pair.compare import INDEX, QWEN, SHARDS, TensorFile, digest, require
from references.loyal_trace import BASE, Dense, attention, delta, mix, ple, sigmoid, silu, softmax

FIXTURES = Path(__file__).resolve().parents[2] / 'qualification/evidence/2026-12-21/loyal'
PROMPTS = {
    'coding': (54, '6c569861b4cd12213ef9fff360efad5073481d20f63dcef44824e17e027bcd52'),
    'review': (164, 'ed661a5889f91d5738490f23818c912078364b95741533d6e19ab38d059f2b47'),
}


def checked_receipt(raw, sha, keys):
    data = json.loads(raw)
    require(data['qwen_sha256'] == sha and data['loyal'] == REVISION and
            set(data['tensors']) == set(keys), 'missing verified Qwen comparison')
    return hashlib.sha256(raw).hexdigest()


def f32(bits):
    require(bits.dtype == np.uint16, 'expected BF16 bits')
    return np.left_shift(bits.astype(np.uint32), 16, out=None).view(np.float32)


def expert_project(gu, down, x, ids, weights, workers):
    """Expand only a selected expert per worker. Preserve router order when summing."""
    require(gu.ndim == 3 and gu.shape[1] % 2 == 0 and
            down.shape == (gu.shape[0], gu.shape[2], gu.shape[1]//2)
            and x.shape == (len(ids), gu.shape[2]) and ids.ndim == 2 and
            ids.shape == weights.shape and ids.dtype.kind in 'iu' and
            ids.size and ids.min() >= 0 and ids.max() < len(gu) and
            not (np.diff(np.sort(ids, axis=1), axis=1) == 0).any(), 'invalid expert batch')
    out = np.empty((ids.size, x.shape[-1]), dtype=np.float32)
    order = np.argsort(ids, axis=None, kind='stable')
    unique, counts = np.unique(ids, return_counts=True)
    groups = np.split(order, np.cumsum(counts)[:-1])

    def project(item):
        idx, positions = item
        gate, up = np.split(x[positions // ids.shape[1]] @ f32(gu[idx]).T, 2, axis=1)
        with np.errstate(over='ignore'):
            h = (gate / (1 + np.exp(-gate))) * up
        out[positions] = h @ f32(down[idx]).T

    list(workers.map(project, zip(unique, groups, strict=True)))
    out *= weights.reshape(-1, 1)
    result = out.reshape(*ids.shape, x.shape[-1]).sum(axis=1)
    require(np.isfinite(result).all(), 'nonfinite routed values')
    return result


class Original:
    """Reuse the prior verified comparison on the same immutable directory."""
    def __init__(self, path, proofs, meta):
        index = path / 'model.safetensors.index.json'
        require(digest(index) == INDEX, 'wrong Qwen index')
        self.index = json.loads(index.read_bytes())['weight_map']
        self.shapes = {**meta['shapes'], **meta['expert_shapes'],
                       **dict.fromkeys(meta['lookup'], meta['lookup_shape'])}
        require(len(self.shapes) == 1102 and set(self.shapes) == set(meta['weight_map']) and
                self.shapes.keys() <= self.index.keys() and set(self.index.values()) == set(SHARDS),
                'Qwen and Loyal key sets')
        self.files = {}
        self.touched = set()
        self.stamps = {}
        self.proofs = {}
        for file, sha in SHARDS.items():
            proof = proofs / (file + '.json')
            raw = proof.read_bytes()
            keys = {k for k in self.shapes if self.index[k] == file}
            self.proofs[file] = checked_receipt(raw, sha, keys)
            shard = path / file
            require(shard.is_file() and not shard.is_symlink() and not shard.stat().st_mode & 0o222,
                    'read-only Qwen shard required')
            self.stamps[shard] = self.stamp(shard)
        for file in SHARDS:
            self.files[file] = TensorFile(path / file)

    @staticmethod
    def stamp(path):
        st = path.stat()
        return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns

    def unchanged(self):
        require(all(self.stamp(path) == old for path, old in self.stamps.items()),
                'original source changed')

    def bits(self, name):
        file = self.index[name]
        self.touched.add(file)
        return self.files[file].get(name, shape=self.shapes[name])

    def release(self):
        # Discard this process's clean file mappings. No system cache flush.
        for file in self.touched:
            self.files[file].buf._mmap.madvise(mmap.MADV_DONTNEED)
        self.touched.clear()

    def get(self, name, rows=slice(None)):
        raw = self.bits(name)[rows]
        if raw.dtype == np.int64:
            return raw.copy()
        return f32(raw)

    def lookup(self, ids):
        rows, width = self.shapes[BASE+'layers.1.ple.ple_embedding.ngram_embedding.shard_0.weight']
        require(ids.shape[1:] == (16,) and 0 <= ids.min() <= ids.max() < 128*rows, 'ngram IDs')
        out = np.empty((ids.size, width), np.float32)
        shards, offsets = np.divmod(ids.ravel(), rows)
        for shard in np.unique(shards):
            positions = np.flatnonzero(shards == shard)
            key = BASE + f'layers.1.ple.ple_embedding.ngram_embedding.shard_{shard}.weight'
            out[positions] = self.get(key, offsets[positions])
        return out.reshape(len(ids), -1)

    def routed(self, layer, batch, workers):
        # Different prompts share only projection reads, never states or attention.
        prefix = BASE + f'layers.{layer}.mlp.experts.'
        values = [np.concatenate(v) for v in zip(*batch, strict=True)]
        result = expert_project(self.bits(prefix+'gate_up_proj'), self.bits(prefix+'down_proj'),
                                *values, workers)
        return np.split(result, np.cumsum([len(x) for x, _, _ in batch])[:-1])


def select(scores):
    require(scores.ndim == 2 and scores.shape[1] == 256 and np.isfinite(scores).all(),
            'invalid router scores')
    ids = np.argsort(-scores, axis=1, stable=True)[:, :8]
    return ids, softmax(np.take_along_axis(scores, ids, axis=1))


def layer_inputs(dense, layer, tokens, x, gate):
    """Single unpadded chunk for each sequence. All attention state is layer private."""
    prefix = BASE + f'layers.{layer}.'
    if layer == 1:
        x += ple(dense, prefix, x, tokens, {})
    h, inject = mix(dense, prefix + 'attn_hyper_connection.', x)
    if layer % 4 == 3:
        y = attention(h, lambda k: dense.get(prefix + 'self_attn.' + k), {})
    else:
        y = delta(h, lambda k: dense.get(prefix + 'linear_attn.' + k), {})
    x += inject * y[:, None]
    h, inject = mix(dense, prefix + 'mlp_hyper_connection.', x)
    def mlp(k):
        return dense.get(prefix + 'mlp.' + k + '.weight')
    logits = h @ gate.T
    shared = silu(h @ mlp('shared_expert.gate_proj').T) * (h @ mlp('shared_expert.up_proj').T)
    y = (shared @ mlp('shared_expert.down_proj').T) * sigmoid(h @ mlp('shared_expert_gate').T)
    return (h, *select(logits)), (logits, inject, y)


def head(dense, x):
    # Score every position. Recompute the final row with the staging oracle's GEMV shape.
    key = BASE+'hyper_connection_mixer.'
    hidden = mix(dense, key, x, final=True)
    last = mix(dense, key, x[-1:], final=True)[0]
    scores = np.empty((len(x), 248320), np.float32)
    for start in range(0, 248320, 4096):
        group = slice(start, start + 4096)
        w = dense.get('lm_head.weight', group)
        scores[:-1, group] = hidden[:-1] @ w.T
        scores[-1, group] = w @ last
    require(np.isfinite(scores).all(), 'invalid vocabulary scores')
    return scores


def distances(a, b):
    """Float64 TV and KL(Qwen || Loyal) after softmax at temperature one."""
    require(a.ndim == 2 and a.shape == b.shape and np.isfinite(a).all() and np.isfinite(b).all(),
            'invalid logit matrices')
    def logp(x):
        x = x.astype(np.float64)
        x -= x.max(1, keepdims=True)
        return x - np.log(np.exp(x).sum(1, keepdims=True))
    left, right = logp(a), logp(b)
    p = np.exp(left)
    return (0.5 * np.abs(p - np.exp(right)).sum(1),
            np.maximum(0, (p * (left - right)).sum(1)))


def overlap(a, b):
    require(a.shape == b.shape and a.ndim == 2, 'rank shape')
    return (a[:, :, None] == b[:, None, :]).any(-1).sum(-1)


def residual(a, b):
    require(a.shape == b.shape and a.ndim >= 2, 'residual shape')
    a, b = [v.reshape(len(v), -1).astype(np.float64) for v in (a, b)]
    norm = lambda x: np.linalg.norm(x, axis=1)
    left, right = norm(a), norm(b)
    require((left > 0).all() and (right > 0).all(), 'empty residual')
    return (a*b).sum(1)/(left*right), norm(a-b)/left


def summarize(rows):
    a = np.asarray(rows, dtype=np.float64)
    require(a.size and np.isfinite(a).all(), 'invalid summary')
    return dict(mean=float(a.mean()), p50=float(np.median(a)), p95=float(np.quantile(a, .95)),
                min=float(a.min()), max=float(a.max()))


def route_stats(q, l, cross, qx, lx):
    qa, qw = select(q)
    la, lw = select(l)
    # TV after selection and renormalization over only the eight active IDs.
    # A missing ID gets zero mass. Use the actual top-eight FP32 coefficients.
    mass = np.zeros_like(q, dtype=np.float64)
    np.put_along_axis(mass, qa, qw, axis=1)
    np.put_along_axis(mass, la, np.take_along_axis(mass, la, axis=1) - lw, axis=1)
    same_input, _ = select(cross)
    tv, kl = distances(q, l)
    cos, rel = residual(qx, lx)
    return dict(overlap=overlap(qa, la), top1_change=qa[:, 0] != la[:, 0],
                order_change=(qa != la).any(1), same_input_overlap=overlap(qa, same_input),
                selected_tv=0.5 * np.abs(mass).sum(1), router_tv=tv, router_kl=kl,
                residual_cosine=cos, residual_relative_l2=rel)


def compare_head(a, b):
    rows = []
    for pos, (q, l) in enumerate(zip(a, b, strict=True)):
        tv, kl = distances(q[None], l[None])
        def top(x):
            ids = np.argsort(-x, stable=True)[:5]
            return dict(ids=ids.tolist(), logits=x[ids].tolist())
        qt, lt = top(q), top(l)
        rows.append(dict(position=pos, qwen=qt, loyal=lt, tv=float(tv[0]), kl=float(kl[0]),
                         overlap=len(set(qt['ids']) & set(lt['ids'])),
                         qwen_logit_for_loyal_top1=float(q[lt['ids'][0]]),
                         loyal_logit_for_qwen_top1=float(l[qt['ids'][0]]),
                         top1_changed=qt['ids'][0] != lt['ids'][0]))
    return rows


def prompts():
    result = {}
    for name, (length, sha) in PROMPTS.items():
        path = FIXTURES / (name+'.json')
        require(digest(path) == sha, 'wrong input ' + name)
        tokens = json.loads(path.read_bytes())
        require(len(tokens) == length and all(type(t) == int and 0 <= t < 248320 for t in tokens),
                'invalid token sequence')
        result[name] = tokens
    return result


def prefill(dense, routed=None):
    """Two independent sequences. Only the original shares projection file reads."""
    tokens = prompts()
    xs = [np.repeat(dense.get(BASE+'embed_tokens.weight', t)[:, None], 4, axis=1)
          for t in tokens.values()]
    output = {name: dict(layers=[]) for name in tokens}
    with ThreadPoolExecutor(max_workers=4) as workers:
        for layer in range(40):
            gate = dense.get(BASE+f'layers.{layer}.mlp.gate.weight')
            inputs = [layer_inputs(dense, layer, t, x, gate)
                      for t, x in zip(tokens.values(), xs, strict=True)]
            batch = [pair[0] for pair in inputs]
            if routed is None:
                values = dense.routed(layer, batch, workers)
                dense.release()
            else:
                values = [routed(layer, *params) for params in batch]
                routed.bank._mmap.madvise(mmap.MADV_DONTNEED)
            for name, x, ((h, ids, _), (logits, inject, y)), value in zip(
                    tokens, xs, inputs, values, strict=True):
                y += value
                x += inject * y[:, None]
                require(np.isfinite(x).all() and x.dtype == np.float32, 'invalid activations')
                output[name]['layers'].append(dict(gate=gate, router=logits, residual=x.copy(),
                                                   ids=ids, hidden=h if routed is None else None))
            print('loyal' if routed is not None else 'qwen', layer,
                  'peak_kib', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, flush=True)
    for name, x in zip(tokens, xs, strict=True):
        item = output[name]
        item['scores'] = head(dense, x)
        if routed is None:
            dense.release()
        else:
            expected = json.loads((FIXTURES / (name+'-report.json')).read_bytes())
            saved = np.asarray([json.loads(line) for line in
                                (FIXTURES / (name+'.jsonl')).read_text().splitlines()])
            ids = np.stack([layer['ids'] for layer in item['layers']], axis=1)
            final = np.argsort(-item['scores'][-1], stable=True)[:5].tolist()
            require(final == expected['final_top5'], 'changed Loyal top IDs')
            require(ids.shape == saved.shape and ids.shape[1:] == (40, 8), 'wrong route fixture')
            item['reference_ordered_matches'] = int((ids == saved).sum())
            matched = (np.sort(ids) == np.sort(saved)).all(-1)
            item['reference_sets_matched'] = int(matched.sum())
            item['reference_sets_differing'] = []
            for layer, pos in np.argwhere(~matched.T):
                scores = np.sort(item['layers'][layer]['router'][pos])
                item['reference_sets_differing'].append(dict(
                    layer=int(layer), position=int(pos), current_margin_8_9=float(scores[-8] - scores[-9]),
                    archived=saved[pos, layer].tolist(), current=ids[pos, layer].tolist()))
            print(name, final, 'Loyal prior route sets matched',
                  item['reference_sets_matched'], 'of', len(ids)*40, flush=True)
    return output


def compare_prompt(original, loyal):
    heads = compare_head(original['scores'], loyal['scores'])
    metrics = []
    for q, l in zip(original['layers'], loyal['layers'], strict=True):
        metrics.append(route_stats(q['router'], l['router'], q['hidden'] @ l['gate'].T,
                                   q['residual'], l['residual']))
    arrays = {name: np.stack([row[name] for row in metrics], axis=1) for name in metrics[0]}
    common = arrays['overlap']
    first = np.argwhere(common.T < 8)
    changed = common.size - int((common == 8).sum())
    counts = dict(rows=common.size, selected=common.size*8, common=int(common.sum()),
                  overlap_histogram=np.bincount(common.ravel(), minlength=9).tolist(),
                  changed_sets=changed, order_changes=int(arrays['order_change'].sum()),
                  top1_changes=int(arrays['top1_change'].sum()),
                  same_input_changed_sets=int((arrays['same_input_overlap'] < 8).sum()),
                  first_change_layer_then_position=first[0].tolist() if len(first) else None)
    if len(first):
        layer, pos = first[0]
        counts['first_change_ids'] = {
            k: v['layers'][layer]['ids'][pos].tolist()
            for k, v in [('qwen', original), ('loyal', loyal)]}
    result = dict(positions=len(heads), routes=counts, final_position=dict(heads[-1]),
                  reference_ordered_matches=loyal['reference_ordered_matches'],
                  reference_sets_matched=loyal['reference_sets_matched'],
                  reference_sets_differing=loyal['reference_sets_differing'],
                  output_tv=summarize([r['tv'] for r in heads]),
                  output_kl=summarize([r['kl'] for r in heads]),
                  output_top1_changes=sum(r['top1_changed'] for r in heads),
                  output_top5_overlap=summarize([r['overlap'] for r in heads]),
                  layer_means={k: v.mean(0).tolist() for k,v in arrays.items()},
                  distributions={k: summarize(v) for k,v in arrays.items()})
    for key, data in [('qwen', original), ('loyal', loyal)]:
        ids = np.stack([row['ids'] for row in data['layers']], axis=1).astype('u1')
        result[key+'_routes_sha256'] = hashlib.sha256(ids.tobytes()).hexdigest()
        for pos, entry in enumerate(heads):
            entry[key + '_experts'] = ids[pos].tolist()
    for pos, entry in enumerate(heads):
        entry['layers'] = {k: v[pos].tolist() for k,v in arrays.items()}
    return result, heads


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'bank', 'original', 'proofs', 'output'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    require(not args.output.exists(), 'new result path required')
    require(verify(args.source) == 149, 'Loyal files')
    packed = Dense(args.source)
    original = Original(args.original, args.proofs, packed.meta)
    start = time.monotonic()
    ours = prefill(packed, Routed(args.bank))
    print('Loyal diagnostic seconds', time.monotonic()-start, flush=True)
    del packed
    start = time.monotonic()
    baseline = prefill(original)
    print('Qwen diagnostic seconds', time.monotonic()-start, flush=True)
    original.unchanged()
    report = dict(qwen=QWEN, loyal=REVISION, prompts={}, input_sha256={k:v[1] for k,v in PROMPTS.items()},
                  proof_sha256=original.proofs, numpy=np.__version__, console_qualified=False,
                  archive_sha256={k:digest(FIXTURES / (k+'.jsonl')) for k in PROMPTS},
                  scope='Strix matched text prefill. FP32 CPU, FP16 KV. No sampling or official scores.',
                  threads={k:os.environ.get(k) for k in ('BONAIRE_LOYAL_THREADS',
                                                         'OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS')})
    args.output.mkdir()
    for name in PROMPTS:
        summary, rows = compare_prompt(baseline[name], ours[name])
        report['prompts'][name] = summary
        with (args.output / (name+'.jsonl')).open('x') as out:
            for row in rows:
                print(json.dumps(row, separators=(',', ':'), allow_nan=False), file=out)
    report['peak_kib'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    with (args.output / 'summary.json').open('x') as out:
        print(json.dumps(report, indent=2, allow_nan=False), file=out)


if __name__ == '__main__':
    main()
