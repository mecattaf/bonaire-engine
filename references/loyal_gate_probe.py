# SPDX-License-Identifier: GPL-3.0-only
"""Compare context-free Engram projections with contextual gates in Loyal v2.
Strix CPU only. Output statistics and input IDs, never weights or cached states.
"""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

from references import loyal_dialect as lexical
from references import loyal_trace as ref
from references.loyal_kernel.routed import Routed

EXAMPLES = {
    'short': ['We watched fish near the bank', 'We withdrew cash near the bank'],
    'long': [s+'. We walked slowly for a while and then stopped near the bank'
             for s in ('The river rose', 'My card failed')],
}


def snapshot_bytes(n, chunk=64):
    """Match the lab format in engines/loyal/pups/snapshot.h."""
    if not 0 < n < 16384:
        raise ValueError('prefix needs a continuation')
    header = f'PUPS-CPU-V2-STATE-1\n{"0"*64}\n{chunk}\n{n}\n'
    parts = dict(identity=len(header), token_ids=4*n, kv=10*n*1024*2,
                 index=10*(n//4+n%4)*128*4, recurrent=30*32*128*128*4,
                 recurrent_conv=30*3*8192*4, ple_conv=9*8192*4)
    return dict(tokens=n, parts=parts, bytes=sum(parts.values()))


def prefix_study(params):
    # Reuse actual inputs and results. Neither a generation nor a cache benchmark.
    actual = json.loads((lexical.EV/'cycles/snapshot.json').read_text())
    recall = json.loads((lexical.EV/'cycles/recall.json').read_text())
    k = actual['prefix_tokens']
    small, large = snapshot_bytes(k), snapshot_bytes(recall['prefix_tokens'])
    if large['bytes'] != recall['resumed']['snapshot']['bytes']:
        raise ValueError('long snapshot layout changed')
    roles = {}
    prefix = None
    reused = []
    for role in lexical.ROLES:
        data = json.loads((lexical.EV/f'roles/{role}.json').read_text())
        if prefix is None:
            prefix = data['prefix_ids']
        if prefix != data['prefix_ids'] or len(prefix) != k:
            raise ValueError('different prefixes')
        suffix = data['suffix_ids']
        rest = suffix + data['generated_ids']
        full = ref.ngram_ids(prefix+rest,*params)
        continuation = ref.ngram_ids(prefix[-2:]+rest,*params)[2:]
        if not np.array_equal(full[k:], continuation):
            raise ValueError('lost lexical history')
        lost = np.count_nonzero(continuation != ref.ngram_ids(rest,*params),axis=1)
        if np.any(lost[2:]):
            raise ValueError('unexpected lexical dependency')
        pages = lexical.page_requests(continuation,len(suffix))
        resumed = lexical.PAGE*sum(map(len,pages))
        trial = actual['roles'][role]
        if (resumed != trial['resumed']['engram_bytes'] or
                small['bytes'] != trial['resumed']['snapshot']['bytes']):
            raise ValueError('cold resume bytes differ from native receipt')
        fresh = trial['fresh']['engram_bytes']
        prefix_rows = set(full[:k].ravel())
        reused.append(prefix_rows.intersection(continuation.ravel()))
        roles[role] = dict(changed_rows_without_predecessors=lost[:3].tolist(),
                           unique_prefix_rows_in_suffix=len(prefix_rows.intersection(continuation[:len(suffix)].ravel())),
                           unique_prefix_rows_in_rest=len(reused[-1]),
                           fresh_bytes=fresh, resumed_bytes=resumed, avoided_bytes=fresh-resumed)
    ids = ref.ngram_ids(prefix,*params)
    requested = sum(map(len,lexical.page_requests(ids,k)))
    avoided = sum(r['avoided_bytes'] for r in roles.values())
    return dict(short=small, long=large, derived_predecessors=prefix[-2:], roles=roles,
                distinct_rows=len(np.unique(ids)), cold_prefix_page_bytes=lexical.PAGE*requested,
                unique_prefix_rows_reused_any=len(set.union(*reused)),
                unique_prefix_rows_reused_all=len(set.intersection(*reused)),
                four_restores_avoided_bytes=avoided,
                four_restores_extra_bytes_from_empty_row_cache=4*requested*lexical.PAGE-avoided)


def layer_zero(dense, routed, tokens):
    """First iteration of ref.trace with all positions retained before layer 1."""
    p = ref.BASE+'layers.0.'
    x = np.repeat(dense.get(ref.BASE+'embed_tokens.weight',tokens)[:,None],4,axis=1)
    h, inject = ref.mix(dense,p+'attn_hyper_connection.',x)
    state = {}
    y = ref.delta(h,lambda k: dense.get(p+'linear_attn.'+k),state)
    x += inject*y[:,None]
    h, inject = ref.mix(dense,p+'mlp_hyper_connection.',x)
    def mlp(k):
        return dense.get(p+'mlp.'+k+'.weight')
    logits = h@mlp('gate').T
    ids = np.argsort(-logits,axis=-1,kind='stable')[:,:8]
    weights = ref.softmax(np.take_along_axis(logits,ids,axis=1))
    shared = ref.silu(h@mlp('shared_expert.gate_proj').T)*(h@mlp('shared_expert.up_proj').T)
    y = (shared@mlp('shared_expert.down_proj').T)*ref.sigmoid(h@mlp('shared_expert_gate').T)
    y += routed(0,h,ids,weights)
    x += inject*y[:,None]
    return x,state['state']


def project(dense, routed, tokens, params, page_file, hashes):
    x,state = layer_zero(dense,routed,tokens)
    p = ref.BASE+'layers.1.'
    def get(k):
        return dense.get(p+'ple.'+k)
    rows = ref.ngram_ids(tokens,*params)
    emb = dense.lookup(rows)
    checked = np.stack([lexical.vector(page_file,hashes,ids) for ids in rows.tolist()])
    if not np.array_equal(checked,emb):
        raise ValueError('raw and authenticated lookup differ')
    key = ref.norm((emb@get('key_proj.weight').T).reshape(x.shape),
                   get('norm_key.weight').reshape(4,-1))
    value = emb@get('value_proj.weight').T
    query = ref.norm(x,get('norm_query.weight').reshape(4,-1))
    dot = (key*query).sum(-1,keepdims=True)/np.float32(2048**.5)
    gate = ref.sigmoid(np.sign(dot)*np.sqrt(np.maximum(np.abs(dot),1e-6)))
    direct = gate*value[:,None]
    z = ref.norm(direct,get('norm_conv.weight').reshape(4,-1)).reshape(len(x),-1)
    filt = get('conv1d.weight')
    conv = ref.causal(z,filt,3).reshape(x.shape)
    added = direct+conv
    if not np.array_equal(added,ref.ple(dense,p,x,tokens,{})) or not np.isfinite(added).all():
        raise ValueError('instrumented PLE differs from oracle')
    return dict(tokens=tokens, rows=rows, emb=emb, key=key, value=value,
                query=query, gate=gate[:,:,0], direct=direct, conv=conv,
                added=added, post=x+added, state=state, z=z, filt=filt)


def compare(a,b):
    # Final-token changes in this branch. Accumulate statistics in FP64.
    x,y = (np.asarray(t,dtype='f8').ravel() for t in (a,b))
    return dict(changed=int(np.count_nonzero(x!=y)),
                rms=float(np.sqrt(np.mean((x-y)**2))),
                relative_l2=float(np.linalg.norm(x-y)/np.linalg.norm(x)),
                max_abs=float(np.max(np.abs(x-y))))


def pair(texts, trials):
    a,b = trials
    n = len(a['tokens'])
    if n != len(b['tokens']) or a['tokens'][-3:] != b['tokens'][-3:]:
        raise ValueError('must compare same-position identical trigrams')
    matches = (a['rows']==b['rows']).sum(axis=1)
    if matches[-1] != 16:
        raise ValueError('expected identical final lexical addresses')
    difference = {k:compare(a[k][-1],b[k][-1]) for k in
                  ('emb','key','value','query','gate','direct','conv','added','post')}
    difference['layer_zero_state'] = compare(a['state'],b['state'])
    # Keep A's actual final token, state and gate. Perturb ONLY the old
    # normalized convolution inputs. The fourth tap is the current position.
    def substitute(tail):
        conv = ref.causal(a['z'][-1:],a['filt'],3,dict(tail=tail))
        candidate = a['direct'][-1]+conv.reshape(4,-1)
        return compare(a['added'][-1],candidate)
    same = substitute(a['z'][-10:-1])
    if same['changed']:
        raise ValueError('failed convolution resume')
    return dict(texts=texts, tokens=[t['tokens'] for t in trials], final_rows=a['rows'][-1].tolist(),
                matching_heads_by_position=matches.tolist(),
                matching_packet_bytes=32*int(matches.sum()),
                same_position_projectable_tokens=int(np.count_nonzero(matches==16)),
                gates=[t['gate'][-1].tolist() for t in trials], differences=difference,
                correct_ring=same, empty_ring=substitute(a['z'][:0]),
                other_ring=substitute(b['z'][-10:-1]))


def study(root):
    import tokenizers
    source = root/'source'
    verified,params = lexical.metadata(source)
    verified('pack.json')
    tokenizer = tokenizers.Tokenizer.from_str(verified('tokenizer.json').decode())
    manifest = {k:v for v,k in (line.split('  ',1) for line in
                               (source/'SHA256SUMS').read_text().splitlines())}
    for name in ('shared.safetensors','embeddings.safetensors'):
        with (source/name).open('rb') as f:
            if hashlib.file_digest(f,'sha256').hexdigest() != manifest[name]:
                raise ValueError('unrecognized source '+name)
    hashes = (root/'pages/pages.sha256').read_bytes()
    if hashlib.sha256(hashes).hexdigest() != lexical.TABLE_SHA256:
        raise ValueError('unrecognized Engram checksums')
    dense = ref.Dense(source)
    routed = Routed(root/'bank')
    routed.workers = 1
    examples = {}
    with (root/'pages/engram.bin').open('rb') as fd:
        for name,texts in EXAMPLES.items():
            tokens = [tokenizer.encode(t,add_special_tokens=False).ids for t in texts]
            examples[name] = pair(texts,[project(dense,routed,t,params,fd,hashes) for t in tokens])
    return dict(scope='Strix Loyal v2 layer zero and layer one Engram only. FP32 CPU. No PS4, logits or attention KV comparison.',
                revision=lexical.REVISION,numpy=np.__version__,tokenizers=tokenizers.__version__,
                verified_layer_zero_slots=len(routed.verified),examples=examples,
                prefix=prefix_study(params))


if __name__ == '__main__':
    print(json.dumps(study(Path(sys.argv[1])),indent=2,allow_nan=False))
