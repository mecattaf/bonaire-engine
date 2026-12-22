# SPDX-License-Identifier: GPL-3.0-only
"""Rank-8 final mixer SFT on first decisions of an inert DSH-shaped protocol.

The only trainable parameters are four FP32 factor matrices. Features and
factors stay in a private scratch directory on the compute host.
"""
import argparse
import json
import os
from pathlib import Path
import platform

import numpy as np

from engines.loyal.prepare import verify
from references.loyal_trace import BASE, Dense, norm
from references.loyal_memory import fit_data as data

RANK = 8
SEED = 147
STEPS = (0, 1, 2, 4, 8, 16, 24)
RATE = 0.0005


def logistic(x):
    return np.exp(-np.logaddexp(0, -x))


def project(x, weight, a, b):
    return x @ weight.T + (x @ a.T) @ b.T


def grad_linear(x, dy, a, b):
    return [(dy @ b).T @ x, dy.T @ (x @ a.T)]


def loss_grad(x, labels, base, factors, backward=True):
    """Exact vocabulary denominator. Four normalized streams per position."""
    down, up, head = base
    a, b, c, d = factors
    n = len(labels)
    if x.shape != (n, 4*head.shape[1]) or not n:
        raise ValueError('feature dimensions')
    z = project(x, down, a, b) * .25
    s = logistic(z)
    hidden = z * s
    gate = logistic(project(hidden, up, c, d))
    blend = (gate*x).reshape(n, 4, -1).mean(axis=1)
    logits = blend @ head.T
    if not np.isfinite(logits).all():
        raise ValueError('nonfinite logits')
    best = logits.argmax(axis=1)
    idx = np.arange(n)
    logs = logits - logits.max(axis=1, keepdims=True)
    target = logs[idx, labels].copy()
    np.exp(logs, out=logs)
    sums = logs.sum(axis=1, keepdims=True)
    loss = float(np.mean(np.log(sums[:,0])-target))
    gradients = []
    if backward:
        # logs now holds unnormalized probabilities.
        logs /= sums
        logs[idx, labels] -= 1
        db = (logs @ head)/n
        dy = (db[:,None,:] * .25).repeat(4, axis=1).reshape(n, -1)*x*gate*(1-gate)
        dz = ((dy @ up) + (dy @ d) @ c) * (s + z*s*(1-s)) * .25
        gradients = grad_linear(x, dz, a, b) + grad_linear(hidden, dy, c, d)
        if any(not np.isfinite(g).all() for g in gradients):
            raise ValueError('nonfinite gradient')
    return loss, best, gradients, logits


def initialize(down, up):
    rng = np.random.default_rng(SEED)
    values = []
    for weight in (down, up):
        m, n = weight.shape
        values += [(rng.standard_normal((RANK,n))/np.sqrt(n)).astype('f'), np.zeros((m,RANK),'f')]
    return values


def measure(loss, best, labels):
    positive = labels == data.CALL
    return dict(loss=loss, correct=int(np.sum(best == labels)),
                call=int(np.sum((best == labels) & positive)),
                abstain=int(np.sum((best == labels) & ~positive)),
                false_calls=int(np.sum((best == data.CALL) & ~positive)),
                other=int(np.sum((best != data.CALL) & (best != data.DECLINE))))


def eligible(base, row):
    return (row['correct'] >= base['correct'] and row['false_calls'] <= base['false_calls']
            and row['other'] <= base['other'] and row['loss'] < base['loss'])


def optimize(x, labels, n, base):
    """Fixed Adam steps. Dev-only selection, including a no-adapter option."""
    values = initialize(*base[:2])
    first = [np.zeros_like(v) for v in values]
    second = [np.zeros_like(v) for v in values]
    trace = []
    pick = None
    for step in range(STEPS[-1]+1):
        loss, best, grads, _ = loss_grad(x[:n], labels[:n], base, values, step < STEPS[-1])
        if step in STEPS:
            train = measure(loss, best, labels[:n])
            dl, dp, _, _ = loss_grad(x[n:], labels[n:], base, values, False)
            dev = measure(dl, dp, labels[n:])
            row = dict(step=step, train=train, dev=dev)
            trace.append(row)
            criterion = (-dev['correct'], dl, step)
            if eligible(trace[0]['dev'], dev) and (pick is None or criterion < pick[0]):
                pick = (criterion, [v.copy() for v in values])
        for v, m, r, g in zip(values, first, second, grads):
            m *= .9
            m += .1*g
            r *= .999
            r += .001*g*g
            update = (m/(1-.9**(step+1))) / (np.sqrt(r/(1-.999**(step+1)))+1e-8)
            v -= RATE*update
    # Keep a development-only negative result inspectable. Do not select
    # weights on the basis of any test set. No automatic deployment.
    if pick is None:
        return trace, None, None
    return trace, pick[0][-1], pick[1]


def dataset(folder, source):
    meta, *rows = map(json.loads,(folder/'features.jsonl').read_bytes().splitlines())
    if (meta['plan_sha256'] != data.plan() or meta['binary'] != data.MIXER or
            meta['template'] != data.e.TEMPLATE or meta['tokenizer'] != data.e.TOK):
        raise ValueError('unexpected training inputs')
    encode, _ = data.e.render(source)
    raw = []
    spec = [(s, c) for s in ('train','dev') for c in data.cases(s)]
    for (split, case), row in zip(spec, rows, strict=True):
        path = folder/(case.key+'.f32')
        ids = encode(case, 'off')
        if (row['split'] != split or row['key'] != case.key or path.is_symlink() or
                row['target'] != (data.CALL if case.tool else data.DECLINE) or
                row['prompt_sha256'] != data.e.digest(data.host.packed(ids)) or
                path.stat().st_size != 32768 or data.sha(path) != row['feature_sha256']):
            raise ValueError('feature mismatch')
        raw.append(np.fromfile(path,dtype='<f4').reshape(4,2048))
    return np.stack(raw), np.array([r['target'] for r in rows]), rows


def train(folder, source, out):
    if platform.node() != 'strix-coordinator' or folder.stat().st_mode & 0o077:
        raise ValueError('isolated Strix lab and private feature store required')
    features, labels, rows = dataset(folder, source)
    verify(source)
    model = Dense(source)
    prefix = BASE + 'hyper_connection_mixer.'
    x = norm(features, model.get(prefix+'hc_norm.weight').reshape(4,-1)).reshape(len(labels), -1)
    down = model.get(prefix+'input_mix_weight_down.weight')
    up = model.get(prefix+'input_mix_weight_up.weight')
    head = np.empty((248320,2048), 'f')
    for start in range(0,len(head),4096):
        sl = slice(start,min(start+4096,len(head)))
        head[sl] = model.get('lm_head.weight',sl)
    base = (down, up, head)
    init = initialize(down, up)
    _, top, _, logits = loss_grad(x, labels, base, init, False)
    native = np.array([r['top5'] for r in rows])
    printed = np.array([r['logits'] for r in rows])
    worst = float(np.max(np.abs(np.take_along_axis(logits,native,axis=1)-printed)))
    if worst > .005 or not np.array_equal(native[:,0],top):
        raise ValueError(f'native readout disagreement: peak {worst}, top mismatch {sum(native[:,0]!=top)}')
    del logits
    trace, step, values = optimize(x, labels, len(data.cases('train')), base)
    result = dict(scope='Offline first-ID fit on fictional DSH decisions only. No console or live tool.',
                  console_qualified=False, plan_sha256=data.plan(), native_top1_matches=len(labels),
                  native_top5_peak_abs_error=worst, seed=SEED, learning_rate=RATE,
                  trace=trace, selected=step, numpy=np.__version__, rank=RANK)
    out.mkdir(mode=0o700)
    if values is not None:
        payload = b''.join(v.astype('<f4').tobytes() for v in values)
        if len(payload) != 540672 or any(not np.isfinite(v).all() for v in values):
            raise ValueError('invalid factors')
        path = out/'mixer.f32'
        with path.open('xb') as f:
            os.fchmod(f.fileno(),0o600)
            f.write(payload)
        result.update(adapter_sha256=data.sha(path), factor_bytes=len(payload))
    with (out/'training.json').open('x') as f:
        print(json.dumps(result, indent=2, allow_nan=False),file=f)
    print(step, result.get('adapter_sha256'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('folder','source','out'):
        parser.add_argument(key, type=Path)
    opt = parser.parse_args()
    train(opt.folder, opt.source, opt.out)
