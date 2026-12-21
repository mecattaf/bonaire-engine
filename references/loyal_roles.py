"""Generate independent greedy role continuations on the Strix CPU reference.

Reuse a common immutable prompt prefix to save lab work only. Every role
starts with its own deep copy of the sequence state. No PS4 code or sampling.
"""
import argparse
import copy
import json
from pathlib import Path

from engines.loyal.prepare import verify
from references.loyal_kernel.routed import Routed
from references.loyal_trace import Dense, EOS, trace

ROLES = {
    'implement': 'Write a replacement C function with all needed checks. Explain each check.',
    'review': 'Review the code for incorrect assumptions and rank the three most important fixes.',
    'test': 'Write table-driven C tests for the boundary cases and describe the expected results.',
    'design': 'Propose a portable file format and an API for this reader. Explain your choices.',
}
ROOT = Path(__file__).resolve().parents[1] / 'qualification/evidence/2026-12-21/loyal'


class LabDense(Dense):
    """Strix only. Cache expanded shared tensors between calls to the oracle."""
    def __init__(self, path):
        super().__init__(path)
        self.expanded = {}

    def get(self, key, rows=slice(None)):
        if not isinstance(rows, slice):
            return super().get(key, rows)
        part = (key, rows.start, rows.stop, rows.step)
        if part not in self.expanded:
            self.expanded[part] = super().get(key, rows)
        return self.expanded[part]


def save_routes(path, routes):
    with path.open('x') as out:
        for route in routes:
            out.write(json.dumps(route, separators=(',', ':')) + '\n')


def run(source, bank, output, steps):
    from tokenizers import Tokenizer
    verify(source)
    encoder = Tokenizer.from_file(str(source / 'tokenizer.json'))
    dense, routed = LabDense(source), Routed(bank)
    review = json.loads((ROOT / 'review.json').read_text())
    code = encoder.decode(review).split('#include', 1)[1].split('Include one boundary')[0].strip()
    context = ('<|im_start|>user\nConsider an exact-read model cache on a machine with 8 GB of shared RAM. '
               'There are 10240 entries. Each entry is 850688 bytes.\n\n#include' + code)
    prefix = encoder.encode(context, add_special_tokens=False).ids
    output.mkdir()
    state = {}
    common, _ = trace(dense, routed, prefix, state)
    save_routes(output / 'prefix.jsonl', common)
    for name, instruction in ROLES.items():
        suffix = '\n\n' + instruction + '<|im_end|>\n<|im_start|>assistant\n<think></think>'
        ids = encoder.encode(suffix, add_special_tokens=False).ids
        cache = copy.deepcopy(state)
        prompt, top = trace(dense, routed, ids, cache)
        generated, routes = [], []
        first = top
        for _ in range(steps):
            if top[0] in (EOS, 248046):
                break
            generated.append(top[0])
            route, top = trace(dense, routed, [top[0]], cache)
            routes.extend(route)
        save_routes(output / (name + '.jsonl'), prompt + routes)
        record = dict(prefix_ids=prefix, suffix_ids=ids, generated_ids=generated,
                      first_top5=first, next_top5=top, greedy=True, console_qualified=False)
        (output / (name + '.json')).write_text(json.dumps(record, indent=2) + '\n')
        print(name, len(generated), encoder.decode(generated), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('source', 'bank', 'output'):
        parser.add_argument(key, type=Path)
    parser.add_argument('--steps', type=int, default=48)
    args = parser.parse_args()
    run(args.source, args.bank, args.output, args.steps)
