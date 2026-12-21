# SPDX-License-Identifier: GPL-3.0-only
"""Isolate Engram lookup differences in a fixed Loyal v2 computation on Strix.
One input changes. The Qwen-row arm is a counterfactual, not a Qwen forward pass.
"""
import argparse
import hashlib
import json
import mmap
from pathlib import Path

import numpy as np

from references import loyal_dialect as lx
from references import loyal_trace as ref
from references.loyal_gate_probe import layer_zero
from references.loyal_kernel.routed import Routed
from references.loyal_pair.compare import INDEX, QWEN, SHARDS, TensorFile, digest, require
from references.loyal_pair.forward import Original, checked_receipt

PROMPTS = {
    "arithmetic": "def add(a, b):\n    return a + b\n\ndef subtract(a, b):\n    return a - b\n\ndef multiply(a, b):\n    return a * b\n\ndef divide(a, b):\n    return a / float(b)\n",
    "prose": "At sunset the river rose and the boats drifted toward the river bank. We walked slowly for a while and then stopped near the old stone bridge. A child pointed to a bright red kite caught in a willow tree, and her father lifted her up to reach it.",
    "lists": "def recent_items(items, cutoff):\n    result = []\n    for key, stamp in items.items():\n        if stamp >= cutoff:\n            result.append((stamp, key))\n    result.sort(reverse=True)\n    return result[:10]\n",
    "refrain": "We stood near the bank and watched the river rise. We stood near the bank and watched the ferry leave. We stood near the bank and watched the moon appear. We stood near the bank and watched the rain fall. We stood near the bank and watched the water."
}
PLE = ref.BASE+'layers.1.ple.'
LOOKUP_FILES = tuple(sorted(SHARDS)[:11])


def proofs(folder, lookup):
    """Check all eleven comparison receipts before opening any BF16 shard."""
    out, seen, tools = {}, set(), set()
    for filename in LOOKUP_FILES:
        raw = (folder/(filename+'.json')).read_bytes()
        doc = json.loads(raw)
        require(doc['qwen_sha256']==SHARDS[filename] and doc['loyal']==lx.REVISION,
                'wrong Qwen or Loyal comparison receipt')
        tools.add(doc['lib_sha256'])
        for key,entry in doc['tensors'].items():
            if entry['group']=='lookup':
                require(key in lookup and key not in seen and entry['count']==lx.ROWS*lx.WIDTH,
                        'bad or duplicate shard record')
                seen.add(key)
        out[filename] = raw
    require(len(tools)==1 and seen==set(lookup) and len(seen)==128,'incomplete lookup audit')
    return out


class Rows(Original):
    """Use only the original table via the existing checked BF16 row reader."""
    def __init__(self, path, folder, meta):
        verified = proofs(folder,meta['lookup'])
        index = path/'model.safetensors.index.json'
        require(digest(index)==INDEX,'wrong Qwen index')
        self.index = json.loads(index.read_bytes())['weight_map']
        self.shapes = dict.fromkeys(meta['lookup'],meta['lookup_shape'])
        require(meta['lookup_shape']==[lx.ROWS,lx.WIDTH] and
                {self.index[k] for k in self.shapes}==set(verified),'unexpected lookup layout')
        self.stamps, self.proofs, self.files, self.touched = {}, {}, {}, set()
        for filename,raw in verified.items():
            keys = {k for k in meta['weight_map'] if self.index[k]==filename}
            self.proofs[filename] = checked_receipt(raw,SHARDS[filename],keys)
            shard = path/filename
            require(shard.is_file() and not shard.is_symlink() and not shard.stat().st_mode & 0o222,
                    'read-only Qwen shard required')
            self.stamps[shard] = self.stamp(shard)
        for file in verified:
            reader = TensorFile(path/file)
            reader.buf._mmap.madvise(mmap.MADV_RANDOM)
            self.files[file] = reader

    def bits(self, name):
        require(name in self.shapes,'only lexical rows are in scope')
        return super().bits(name)


def projection(x, emb, get):
    k = ref.norm((emb@get('key_proj.weight').T).reshape(x.shape),
                 get('norm_key.weight').reshape(4,-1))
    value = emb@get('value_proj.weight').T
    q = ref.norm(x,get('norm_query.weight').reshape(4,-1))
    score = (q*k).sum(-1,keepdims=True)/np.float32(2048**.5)
    gate = ref.sigmoid(np.sign(score)*np.sqrt(np.maximum(np.abs(score),1e-6)))
    return dict(lookup=emb, key=k, value=value, gate=gate)


def inject(gate, value, get):
    direct = gate*value[:,None]
    z = ref.norm(direct,get('norm_conv.weight').reshape(4,-1))
    conv = ref.causal(z.reshape(len(z),-1),get('conv1d.weight'),3).reshape(z.shape)
    return dict(direct=direct, conv=conv, addition=direct+conv)


def arms(x, original, loyal, get):
    a,b = (projection(x,emb,get) for emb in (original,loyal))
    for arm in (a,b):
        arm.update(inject(arm['gate'],arm['value'],get))
        arm['residual'] = x+arm['addition']
    # Change one branch at a time and replay the entire causal convolution.
    # These are controlled interventions, not additive error contributions.
    a['gate_only'] = a['value_only'] = a['addition']
    b['gate_only'] = inject(b['gate'],a['value'],get)['addition']
    b['value_only'] = inject(a['gate'],b['value'],get)['addition']
    return a,b


def metrics(a,b):
    require(a.shape==b.shape and len(a)>0,'incompatible arrays')
    x,y = [np.asarray(t,dtype='f8').reshape(len(t),-1) for t in (a,b)]
    norm = np.linalg.norm
    base = norm(x,axis=1)
    require(np.isfinite(x).all() and np.isfinite(y).all() and np.all(base>0) and norm(y)>0,
            'undefined error metric')
    diff = norm(x-y,axis=1)/base
    return dict(relative_l2=float(norm(x-y)/norm(x)), cosine=float(np.sum(x*y)/(norm(x)*norm(y))),
                median_token_relative_l2=float(np.median(diff)), max_token_relative_l2=float(diff.max()))


def summary(a,b):
    stages = {k:metrics(a[k],b[k]) for k in a}
    x,y = a['gate'].astype('f8'),b['gate'].astype('f8')
    gap = abs(x-y)
    return dict(tokens=len(x), stages=stages, gates=dict(
        count=x.size, mean_abs_gap=float(gap.mean()), max_abs_gap=float(gap.max()),
        at_least_01=int((gap>=.1).sum()), half_crossings=int(((x>=.5)!=(y>=.5)).sum())))


def evaluate(dense, routed, original, tokens, params, get, fd, hashes):
    rows = ref.ngram_ids(tokens,*params)
    x,_ = layer_zero(dense,routed,tokens)
    before = x.copy()
    loyal = dense.lookup(rows)
    checked = np.stack([lx.vector(fd,hashes,ids) for ids in rows.tolist()])
    require(np.array_equal(loyal,checked),'Loyal source rows differ from verified pages')
    bf16 = original.lookup(rows)
    a,b = arms(x,bf16,loyal,get)
    # Check every position of the local FP32 PLE, including the two
    # predecessor tokens and all dilated taps, using each table separately.
    class Fixture:
        def __init__(self, values):
            self.values = values

        def get(self, name):
            return dense.get(name)

        def lookup(self, ids):
            require(np.array_equal(ids,rows),'mismatched token history')
            return self.values

    for arm in (a,b):
        oracle = ref.ple(Fixture(arm['lookup']),ref.BASE+'layers.1.',x,tokens,{})
        require(np.array_equal(arm['addition'],oracle),'PLE oracle mismatch')
    require(np.array_equal(x,before),'changed layer-zero residual')
    return rows,(a,b)


def study(root, path, folder):
    import tokenizers
    source = root/'source'
    verified,params = lx.metadata(source)
    model = json.loads(verified('pack.json'))
    original = Rows(path,folder,model)
    tokenizer = tokenizers.Tokenizer.from_str(verified('tokenizer.json').decode())
    manifest = {k:v for v,k in (line.split('  ',1) for line in
                               (source/'SHA256SUMS').read_text().splitlines())}
    for name in ('shared.safetensors','embeddings.safetensors'):
        require(digest(source/name)==manifest[name],'wrong Loyal source')
    hashes = (root/'pages/pages.sha256').read_bytes()
    require(hashlib.sha256(hashes).hexdigest()==lx.TABLE_SHA256,'wrong page digests')
    dense, routed = ref.Dense(source), Routed(root/'bank')
    routed.workers = 1
    cache = {}
    def get(key):
        if key not in cache:
            cache[key] = dense.get(PLE+key)
        return cache[key]
    runs = []
    items = {}
    with (root/'pages/engram.bin').open('rb') as fd:
        for name,text in PROMPTS.items():
            tokens = tokenizer.encode(text,add_special_tokens=False).ids
            require(len(tokens)==54,'unexpected tokenization')
            ids,pair = evaluate(dense,routed,original,tokens,params,get,fd,hashes)
            items[name] = dict(text=text, token_ids=tokens, unique_rows=len(np.unique(ids)),
                               rows_sha256=hashlib.sha256(ids.astype('<u4').tobytes()).hexdigest(),
                               **summary(*pair))
            runs.append(pair)
    original.unchanged()
    combined = [{k:np.concatenate([pair[i][k] for pair in runs]) for k in runs[0][i]}
                for i in range(2)]
    return dict(scope='Fixed Loyal layer 0, Qwen BF16 versus Loyal lexical rows only. '
                      'Loyal projections and gates, FP32 CPU. No downstream logits, KV or quality test.',
                qwen=QWEN, loyal=lx.REVISION, numpy=np.__version__,tokenizers=tokenizers.__version__,
                verified_layer_zero_slots=len(routed.verified), proof_sha256=original.proofs,
                touched_shards=sorted(original.touched), prompts=items, pooled=summary(*combined))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('prepared','original','proofs'):
        parser.add_argument(key,type=Path)
    args = parser.parse_args()
    print(json.dumps(study(args.prepared,args.original,args.proofs),indent=2,allow_nan=False))
