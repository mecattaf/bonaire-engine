"""Attended Strix lab. One exact synthetic key at the start of a long prompt."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

import numpy as np

from engines.loyal.plan import CONTEXT, REVISION
from engines.loyal.prepare import verify
from references.loyal_gpu.device import Device, digest
from references.loyal_gpu.step import Graph, ENGRAM
from references.loyal_trace import Dense

ANSWER = '728491'
PREFIX = ('<|im_start|>user\nRead this operations journal. The unlock code for the blue cabinet is '
          + ANSWER + '. Remember the six digits.\n')
FILL = ('Routine update. The library remains open and the books are on the shelves. '
        'The windows are clean and the lights work. No changes were made.\n')
QUERY = ('\nQuestion: What is the six-digit unlock code for the blue cabinet? '
         'Return only the digits.\n<|im_end|>\n<|im_start|>assistant\n<think></think>\n\n')


def prompt(tk, length):
    front, filler, end = (tk.encode(text).ids for text in (PREFIX, FILL, QUERY))
    middle = length - len(front) - len(end)
    if middle < 1:
        raise ValueError('prompt too short')
    ids = front + (filler * ((middle + len(filler)-1) // len(filler)))[:middle] + end
    if len(ids) != length or tk.decode(ids).count(ANSWER) != 1:
        raise ValueError('invalid synthetic prompt')
    return ids, len(front), length - len(end)


def run(graph, tk, length, steps):
    tokens, front, query = prompt(tk, length)
    g = graph
    begin = time.perf_counter()
    last = begin
    segments = []
    prev = 0
    for i, t in enumerate(tokens, 1):
        _, scores, _, _ = g.append(t, head=i == len(tokens))
        if i in (1, 16, 64, 128, 2051, 2052, length) or not i % 256:
            now = time.perf_counter()
            segments.append(dict(position=i, elapsed=now-last, slot_reads=g.experts.reads-prev))
            last, prev = now, g.experts.reads
            print(i, round(now-begin, 2), prev, file=sys.stderr, flush=True)
    generated = []
    for _ in range(steps):
        token = int(np.argmax(scores))
        if token in (248044, 248046):
            break
        generated.append(token)
        _, scores, _, _ = g.append(token)
    end = time.perf_counter()
    answer = tk.decode(generated)
    return dict(revision=REVISION, device=g.dev.hip.name, prompt_tokens=length, total_positions=g.pos,
                prefix_length=front, query_start=query, greedy_ids=generated, response=answer,
                expected=ANSWER, exact_digits=answer.strip() == ANSWER, greedy=True,
                prompt_sha256=hashlib.sha256(np.asarray(tokens, dtype='<u4').tobytes()).hexdigest(),
                pages_sha256=ENGRAM, prefill_seconds=last-begin, generation_seconds=end-last,
                segments=segments, verified_slots=g.experts.reads, sparse_steps=g.index.sparse_calls,
                modules=g.dev.hashes, launches=g.dev.launches, script_sha256=digest(Path(__file__)),
                console_qualified=False, scope='Strix HIP single repeated-filler prompt only')


if __name__ == '__main__':
    from tokenizers import Tokenizer
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('source', 'bank', 'pages', 'lab'):
        parser.add_argument(key, type=Path)
    parser.add_argument('--length', type=int, default=2112)
    parser.add_argument('--steps', type=int, default=12)
    args = parser.parse_args()
    if args.length < 1 or args.steps <= 0 or args.length + args.steps > CONTEXT:
        parser.error('expected a positive prompt plus continuation within 16K')
    verify(args.source)
    tk = Tokenizer.from_file(str(args.source / 'tokenizer.json'))
    d = Device(args.lab, Dense(args.source))
    try:
        g = Graph(d, args.bank, args.pages, 1958, 3625, 4, indexed=True)
        try:
            print(json.dumps(run(g, tk, args.length, args.steps), indent=2))
        finally:
            g.close()
    finally:
        d.close()
