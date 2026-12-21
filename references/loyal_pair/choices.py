# SPDX-License-Identifier: GPL-3.0-only
"""Two Strix CPU references on the twelve fixed direct, unrotated-panel prompts."""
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

from references import loyal_choices, loyal_panel
from references.loyal_pair import forward as fw
from references.loyal_pair.compare import digest, require

TOKENIZER = 'acfb8b5f1aefe5b6705cb33f4bd82e0525efcd6c26658f26a15397696983262e'
TASKS = 'dcfd09d01eadd0898f023652f7f848b4f41ef7b3df6559904b242459293ce33b'
PANEL = 'eec83d0bd448a60a9f0884e83b239a50ff32f1d267cd4c60cc988402076227da'
LETTERS = 'ABCD'


def panel():
    path = fw.FIXTURES / 'cycles/decision.jsonl'
    require(digest(path) == PANEL and digest(Path(loyal_choices.__file__)) == TASKS,
            'unexpected native decisions or prompts')
    entries = [json.loads(row) for row in path.read_text().splitlines()]
    loyal_panel.evaluate(entries)  # Check all answer keys, design cells and letter logits.
    return {r['task']: r for r in entries if r['lane'] == r['rotation'] == 0}


def fixtures(left, right, prior):
    def ids(text):
        a, b = [t.encode(text, add_special_tokens=False).ids for t in (left, right)]
        require(a == b and len(a) > 0 and all(type(v) == int and 0 <= v < 248320 for v in a),
                'unmatched token IDs')
        return a
    require([ids(s) for s in LETTERS] == [[32], [33], [34], [35]], 'letter IDs')
    cases = []
    for i, (name, _, _) in enumerate(loyal_choices.CASES):
        text, offset = loyal_choices.task(i, 0, 0)
        tokens = ids(text)
        ref = prior[name]
        require(ref['task'] == name and ref['lane'] == ref['rotation'] == 0 and
                ref['offset'] == offset and ref['positions'] == len(tokens), 'unmatched native cell')
        cases.append(dict(task=name, offset=offset, correct=LETTERS[-offset % 4],
                          text_sha256=hashlib.sha256(text.encode()).hexdigest(),
                          prompt_ids=tokens, positions=len(tokens),
                          native={k:ref[k] for k in ('top', 'letter_logits', 'greedy', 'forced')}))
    require(len(cases) == len(prior) == 12, 'expected twelve questions')
    return cases


class SparseOriginal(fw.Original):
    """Limit speculative file reads only for scattered row lookups."""
    def get(self, name, rows=slice(None)):
        if name == fw.BASE+'embed_tokens.weight' or '.ngram_embedding.shard_' in name:
            mapping = self.files[self.index[name]].buf._mmap
            mapping.madvise(mmap.MADV_RANDOM)
            try:
                return super().get(name, rows)
            finally:
                mapping.madvise(mmap.MADV_NORMAL)
        return super().get(name, rows)


def combined(routed, layer, batch):
    merged = [np.concatenate(v) for v in zip(*batch, strict=True)]
    y = routed(layer, *merged)
    return np.split(y, np.cumsum([len(x) for x, _, _ in batch])[:-1])


def final_logits(dense, xs):
    # Keep one GEMV per prompt as in loyal_trace.trace(), sharing each weight tile.
    last = [fw.mix(dense, fw.BASE+'hyper_connection_mixer.', x[-1:], final=True)[0] for x in xs]
    scores = np.empty((len(last), 248320), np.float32)
    for start in range(0, 248320, 4096):
        group = slice(start, start+4096)
        weights = dense.get('lm_head.weight', group)
        for i, row in enumerate(last):
            scores[i, group] = weights @ row
    require(np.isfinite(scores).all(), 'invalid vocabulary scores')
    return scores


def score_all(cases, dense, routed=None):
    """One independent history per prompt. Share file reads for routed projections and head."""
    start = time.monotonic()
    name = 'qwen' if routed is None else 'loyal'
    inputs = [c['prompt_ids'] for c in cases]
    xs = [np.repeat(dense.get(fw.BASE+'embed_tokens.weight', t)[:, None], 4, axis=1)
          for t in inputs]
    with ThreadPoolExecutor(max_workers=4) as workers:
        for layer in range(40):
            gate = dense.get(fw.BASE+f'layers.{layer}.mlp.gate.weight')
            work = [fw.layer_inputs(dense, layer, t, x, gate)
                    for t, x in zip(inputs, xs, strict=True)]
            batch = [pair[0] for pair in work]
            if routed is None:
                values = dense.routed(layer, batch, workers)
                dense.release()
            else:
                values = combined(routed, layer, batch)
                routed.bank._mmap.madvise(mmap.MADV_DONTNEED)
            for x, (_, (_, inject, y)), value in zip(xs, work, values, strict=True):
                y += value
                x += inject * y[:, None]
                require(np.isfinite(x).all() and x.dtype == np.float32, 'invalid residual')
            print(name, layer, 'seconds', round(time.monotonic()-start, 2), 'peak_kib',
                  resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, flush=True)
    scores = final_logits(dense, xs)
    if routed is None:
        dense.release()
    return scores


def decide(scores, offset):
    require(scores.ndim == 1 and len(scores) >= 36 and np.isfinite(scores).all() and
            type(offset) == int and 0 <= offset < 4, 'invalid answer vector')
    top = int(np.argmax(scores))
    letters = scores[32:36]
    rank = np.argsort(-letters, kind='stable')
    return dict(top=top, letter_logits=letters.tolist(),
                ranking=''.join(LETTERS[i] for i in rank),
                greedy=(top-32+offset) % 4 if 32 <= top <= 35 else None,
                forced=(int(rank[0])+offset) % 4,
                margin=float(letters[rank[0]]-letters[rank[1]]))


def summarize(rows, kind):
    q, l, n = [[r[model][kind] for r in rows] for model in ('qwen', 'loyal', 'native')]
    def count(answers):
        return dict(correct=answers.count(0), invalid=answers.count(None))
    return dict(qwen=count(q), loyal=count(l), native=count(n),
                both_correct=sum(a == b == 0 for a,b in zip(q,l,strict=True)),
                qwen_only_correct=sum(a == 0 and b != 0 for a,b in zip(q,l,strict=True)),
                loyal_only_correct=sum(a != 0 and b == 0 for a,b in zip(q,l,strict=True)),
                neither_correct=sum(a != 0 and b != 0 for a,b in zip(q,l,strict=True)),
                different_answers=sum(a != b for a,b in zip(q,l,strict=True)),
                loyal_native_differences=sum(a != b for a,b in zip(l,n,strict=True)))


def compare(cases, qwen, loyal):
    heads = fw.compare_head(qwen, loyal)
    rows = []
    for case, head, q, l in zip(cases, heads, qwen, loyal, strict=True):
        head.pop('position')  # Here each row is the final token of a different prompt.
        for key, scores in [('qwen', q), ('loyal', l)]:
            head[key].update(decide(scores, case['offset']))
        rows.append(dict(**case, **head))
    return dict(results=rows, greedy=summarize(rows, 'greedy'), forced=summarize(rows, 'forced'),
                output_tv=fw.summarize([r['tv'] for r in rows]),
                output_kl=fw.summarize([r['kl'] for r in rows]),
                top_changes=sum(r['top1_changed'] for r in rows),
                loyal_native_top_changes=sum(r['loyal']['top'] != r['native']['top'] for r in rows))


def main():
    import tokenizers
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'bank', 'original', 'proofs', 'output'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    require(not args.output.exists(), 'new result path required')
    left = args.original / 'tokenizer-compat/tokenizer.json'
    right = args.source / 'tokenizer.json'
    require(digest(left) == digest(right) == TOKENIZER, 'unverified tokenizer')
    cases = fixtures(tokenizers.Tokenizer.from_file(str(left)),
                     tokenizers.Tokenizer.from_file(str(right)), panel())
    require(fw.verify(args.source) == 149, 'Loyal files')
    packed = fw.Dense(args.source)
    original = SparseOriginal(args.original, args.proofs, packed.meta)
    loyal = score_all(cases, packed, fw.Routed(args.bank))
    del packed
    qwen = score_all(cases, original)
    original.unchanged()
    report = compare(cases, qwen, loyal)
    report.update(scope='Strix text CPU, FP32 accumulation, FP16 KV, one prediction per prompt.',
                  console_qualified=False, held_out=False, lane=0, rotation=0, thinking=False,
                  positions=sum(r['positions'] for r in cases), qwen=fw.QWEN, loyal=fw.REVISION,
                  tokenizers=tokenizers.__version__, numpy=np.__version__, tokenizer_sha256=TOKENIZER,
                  tasks_sha256=TASKS, native_panel_sha256=PANEL, proof_sha256=original.proofs,
                  peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                  threads={k:os.environ.get(k) for k in ('BONAIRE_LOYAL_THREADS',
                                                         'OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS')})
    args.output.mkdir()
    with (args.output / 'paired.json').open('x') as out:
        print(json.dumps(report, indent=2, allow_nan=False), file=out)
    print(report['greedy'], report['forced'], flush=True)


if __name__ == '__main__':
    main()
