# SPDX-License-Identifier: GPL-3.0-only
"""Trace a lookup-only intervention through Loyal v2. No state or weights written."""
import argparse
import hashlib
import json
import mmap
import os
from pathlib import Path

import numpy as np

from references import loyal_trace as ref
from references.loyal_kernel.routed import Routed
from references.loyal_pair import forward, lexical
from references.loyal_pair.compare import QWEN, digest, require

FEED = ('arithmetic','prose')
PIN = '6078de773e1b371e4f9fe9cdb164217ceaa7ea66c0b312c450a0c5046da458b3'


def sha(array):
    return hashlib.sha256(array.tobytes(order='C')).hexdigest()


def same(a,b,label):
    require(a.shape==b.shape and a.dtype==b.dtype and a.tobytes()==b.tobytes(),
            'control mismatch at '+label)


def consume(dense, routed, layer, tokens, x, gate, addition=None, control=False):
    """Apply one complete block. Capture actual FP16 attention rows before release."""
    cache = {}
    if control:
        require(addition is None,'control uses native lookup')
        batch,details = forward.layer_inputs(dense,layer,tokens,x,gate)
        h,ids,weights = batch
        logits,inject,y = details
    else:
        require((layer==1)==(addition is not None),'only block 1 accepts lexical inputs')
        if addition is not None:
            x += addition
        p = ref.BASE+f'layers.{layer}.'
        h,inject = ref.mix(dense,p+'attn_hyper_connection.',x)
        if layer%4==3:
            y = ref.attention(h,lambda k:dense.get(p+'self_attn.'+k),cache)
        else:
            y = ref.delta(h,lambda k:dense.get(p+'linear_attn.'+k),cache)
        x += inject*y[:,None]
        h,inject = ref.mix(dense,p+'mlp_hyper_connection.',x)
        def mlp(k):
            return dense.get(p+'mlp.'+k+'.weight')
        logits = h@gate.T
        ids,weights = forward.select(logits)
        shared = ref.silu(h@mlp('shared_expert.gate_proj').T)*(h@mlp('shared_expert.up_proj').T)
        y = (shared@mlp('shared_expert.down_proj').T)*ref.sigmoid(h@mlp('shared_expert_gate').T)
    y += routed(layer,h,ids,weights)
    x += inject*y[:,None]
    require(x.dtype==np.float32 and np.isfinite(x).all(),'invalid stream')
    return logits,ids,cache


def kv(a,b):
    require(a.shape==b.shape and a.shape[1:]==(2,256) and a.dtype==b.dtype==np.float16,
            'unexpected KV layout')
    changed = (a.view('u2')!=b.view('u2')).reshape(len(a),-1)
    return dict(elements=a.size,changed=int(changed.sum()),
                changed_positions=int(changed.any(1).sum()),**lexical.metrics(a,b))


def route_delta(a,b,ax,bx):
    qa,qi,qcache = a
    la,li,lcache = b
    stats = forward.route_stats(qa,la,qa,ax,bx)
    common = stats['overlap']
    margin = np.sort(la,axis=1)
    gap = margin[:,-8]-margin[:,-9]
    changed = common<8
    return dict(changed_sets=int(changed.sum()), common_ids=int(common.sum()),
                order_changes=int(stats['order_change'].sum()), top1_changes=int(stats['top1_change'].sum()),
                mean_router_tv=float(stats['router_tv'].mean()),mean_selected_tv=float(stats['selected_tv'].mean()),
                mean_boundary_gap_changed=float(gap[changed].mean()) if changed.any() else None,
                mean_boundary_gap_same=float(gap[~changed].mean()) if (~changed).any() else None,
                residual=lexical.metrics(ax,bx),
                kv={k:kv(qcache[k],lcache[k]) for k in ('k','v') if k in qcache})


def gather(a,b):
    # Both use all Loyal blocks. Rename the helper's generic labels immediately.
    rows = forward.compare_head(a,b)
    for row in rows:
        row['original_rows'] = row.pop('qwen')
        row['published'] = row.pop('loyal')
        row['original_rows_logit_for_published_top1'] = row.pop('qwen_logit_for_loyal_top1')
        row['published_logit_for_original_rows_top1'] = row.pop('loyal_logit_for_qwen_top1')
    return rows


def summary(rows, layers):
    routes = {}
    counts = ('changed_sets','common_ids','order_changes','top1_changes')
    for key in counts:
        routes[key] = sum(layer[key] for layer in layers)
    routes['positions_by_layers'] = len(rows)*len(layers)
    routes['first_set_change_layer'] = next((i for i,l in enumerate(layers) if l['changed_sets']),None)
    attention = [layer['kv'] for layer in layers if layer['kv']]
    totals = {k:{field:sum(layer[k][field] for layer in attention)
                 for field in ('elements','changed','changed_positions')} for k in ('k','v')}
    return dict(routes=routes,kv=totals,positions=len(rows),
                top1_changes=sum(r['top1_changed'] for r in rows),
                top5_overlap=forward.summarize([r['overlap'] for r in rows]),
                tv=forward.summarize([r['tv'] for r in rows]), kl=forward.summarize([r['kl'] for r in rows]),
                final=dict(rows[-1]))


def intervention(dense, routed, original, item, params, fd, hashes):
    tokens = item['token_ids']
    get = lambda key: dense.get(lexical.PLE+key)
    ids,arms = lexical.evaluate(dense,routed,original,tokens,params,get,fd,hashes)
    require(sha(ids.astype('<u4'))==item['rows_sha256'],'different row sequence')
    stats = lexical.summary(*arms)
    for stage in ('lookup','addition','residual'):
        for key,value in stats['stages'][stage].items():
            require(abs(item['stages'][stage][key]-value)<=1e-10,'lexical metric mismatch')
    return arms


def run(name,dense,routed,item,arms):
    tokens = item['token_ids']
    x = np.repeat(dense.get(ref.BASE+'embed_tokens.weight',tokens)[:,None],4,axis=1)
    ax,bx,control = x,x.copy(),x.copy()
    logs,ids_a,ids_b = [],[],[]
    for layer in range(40):
        gate = dense.get(ref.BASE+f'layers.{layer}.mlp.gate.weight')
        if layer==1:
            same(ax,bx,'pre-injection state')
            for residual,arm in zip((ax,bx),arms,strict=True):
                same(residual+arm['addition'],arm['residual'],'lexical replay')
        a = consume(dense,routed,layer,tokens,ax,gate,arms[0]['addition'] if layer==1 else None)
        b = consume(dense,routed,layer,tokens,bx,gate,arms[1]['addition'] if layer==1 else None)
        c = consume(dense,routed,layer,tokens,control,gate,control=True)
        for label,l,r in [('routes',b[1],c[1]),('router scores',b[0],c[0]),('state',bx,control)]:
            same(l,r,f'{layer} '+label)
        if layer==0:
            same(ax,bx,'layer 0 residual')
            same(a[0],b[0],'layer 0 router')
            first = sha(ax)
        ids_a.append(a[1].astype('u1'))
        ids_b.append(b[1].astype('u1'))
        logs.append(route_delta(a,b,ax,bx))
        routed.bank._mmap.madvise(mmap.MADV_DONTNEED)
        if layer%10==9:
            print(name,'finished',layer+1,'layers',flush=True)
    require(sum(bool(l['kv']) for l in logs)==10,'missing attention layers')
    a,b = forward.head(dense,ax),forward.head(dense,bx)
    same(b,forward.head(dense,control),'all vocabulary scores')
    rows = gather(a,b)
    routes = [np.stack(choices,axis=1) for choices in (ids_a,ids_b)]
    receipt = summary(rows,logs)
    receipt.update(layer_zero_sha256=first,original_rows_logits_sha256=sha(a),published_logits_sha256=sha(b),
                   original_rows_routes_sha256=sha(routes[0]),published_routes_sha256=sha(routes[1]),
                   rows_sha256=item['rows_sha256'],layers=logs)
    for t,row in enumerate(rows):
        row['original_rows_experts'] = routes[0][t].tolist()
        row['published_experts'] = routes[1][t].tolist()
    return receipt,rows


def chart(report):
    """Render the archived layer traces without loading any weights."""
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="600" viewBox="0 0 1040 600">',
           '<title>Effect of changing only the lexical rows on two Loyal v2 prefills</title>',
           '<rect width="100%" height="100%" fill="#ffffff"/>',
           '<g font-family="DejaVu Sans,sans-serif" fill="#192b3a">']

    def label(x,y,text,size=14,anchor='start'):
        svg.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}">{text}</text>')

    def line(points,color,style='stroke-width="1"'):
        path = ' '.join(f'{x:.2f},{y:.2f}' for x,y in points)
        svg.append(f'<polyline points="{path}" stroke="{color}" fill="none" {style}/>')

    label(32,38,'Through 40 Loyal blocks with only the Engram rows changed',23)
    label(32,65,'Each prompt has 54 fixed input positions. The two runs match at block 0.',15)
    styles = [('#006b79','stroke-width="3"'),('#bb4918','stroke-width="3" stroke-dasharray="8 4"')]
    for x,text,(color,style) in zip((705,869),('Python','Prose'),styles):
        line([(x,60),(x+40,60)],color,style)
        label(x+48,65,text,15)
    for start,upper,title in [(110,40,'Relative change in the residual stream'),
                              (348,100,'Positions where the set of eight selected experts changed')]:
        label(32,start,title,17)
        for j in range(5):
            y = start+20+40*j
            line([(77,y),(974,y)],'#dce4ec')
            label(67,y+5,f'{upper*(4-j)//4}%',anchor='end')
        for layer in (0,5,10,15,20,25,30,35,39):
            label(77+23*layer,start+202,layer,anchor='middle')
        for name,(color,style) in zip(FEED,styles):
            job = report['prompts'][name]
            points = []
            for i,l in enumerate(job['layers']):
                value = l['changed_sets']/job['positions'] if upper==100 else l['residual']['relative_l2']
                require(0<=value<=upper/100,'extend plot axis')
                points.append((77+23*i,start+180-160*100*value/upper))
            line(points,color,style)
    label(523,578,'Block index · Strix CPU · Original BF16 rows compared with published ternary rows',14,'middle')
    return '\n'.join([*svg,'</g>','</svg>'])


def study(root,path,folder,out):
    evidence = lexical.lx.EV/'lexical/study.json'
    require(digest(evidence)==PIN,'wrong lexical study')
    prior = json.loads(evidence.read_text())
    source = root/'source'
    verified,params = lexical.lx.metadata(source)
    model = json.loads(verified('pack.json'))
    original = lexical.Rows(path,folder,model)
    require(original.proofs==prior['proof_sha256'],'changed comparison receipts')
    manifest = {k:v for v,k in (line.split('  ',1) for line in
                               (source/'SHA256SUMS').read_text().splitlines())}
    for name in ('shared.safetensors','embeddings.safetensors'):
        require(digest(source/name)==manifest[name],'wrong Loyal source')
    hashes = (root/'pages/pages.sha256').read_bytes()
    require(hashlib.sha256(hashes).hexdigest()==lexical.lx.TABLE_SHA256,'wrong page digests')
    dense, routed = ref.Dense(source), Routed(root/'bank')
    require(1<=routed.workers<=2,'use one or two routed workers')
    items = {name:prior['prompts'][name] for name in FEED}
    with (root/'pages/engram.bin').open('rb') as fd:
        inputs = {k:intervention(dense,routed,original,v,params,fd,hashes) for k,v in items.items()}
    original.unchanged()
    print('both lexical interventions matched the prior study',flush=True)
    results = {}
    records = {}
    for name,fixture in items.items():
        results[name],records[name] = run(name,dense,routed,fixture,inputs[name])
    original.unchanged()
    out.mkdir()
    report = dict(scope='Two Loyal v2 prefills per comparison. Only PLE row source differs. '
                        'Separate published-row replay matched native Python PLE path bitwise. No generation.',
                  qwen_table=QWEN,loyal=lexical.lx.REVISION,lexical_receipt_sha256=PIN,console_qualified=False,
                  verified_slots=len(routed.verified),numpy=np.__version__,workers=routed.workers,
                  blas_threads=os.getenv('OPENBLAS_NUM_THREADS'),prompts=results)
    for name,rows in records.items():
        file = out/(name+'.jsonl')
        with file.open('x') as stream:
            for row in rows:
                print(json.dumps(row,separators=(',',':'),allow_nan=False),file=stream)
        results[name]['records_sha256'] = digest(file)
    (out/'layers.svg').write_text(chart(report)+'\n')
    with (out/'summary.json').open('x') as stream:
        print(json.dumps(report,indent=2,allow_nan=False),file=stream)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('prepared','original','proofs','output'):
        parser.add_argument(key,type=Path)
    args = parser.parse_args()
    require(not args.output.exists(),'fresh destination required')
    study(args.prepared,args.original,args.proofs,args.output)
