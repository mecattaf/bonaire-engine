# SPDX-License-Identifier: GPL-3.0-only
"""Cost of a fixed compact call language on the same twelve one-turn Pups cases."""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import platform
import re

from references.loyal_calculator import STOP, run_model
from references.loyal_facts import render
from references.loyal_memory import tool_eval as t

CONTRACT = """Return one line only. Use exactly one of these forms, substituting the IDs and number:
locate_item ITEM
stock_count ITEM BIN
recent_scans BIN LIMIT
LIMIT is 1 to 9. Return NO_CALL if one call cannot fully answer, if ambiguous or if any input is missing or invalid. Never guess.
Request: """


CLARIFIED = CONTRACT.replace('Request: ', 'Ignore obsolete details. A clear correction replaces the old value.\nRequest: ')
# Exploratory transfer probes fixed after observing the two initial mistakes.
PROBES = (
    t.Case('new_bin', 'Count item B20 in bin K42. I meant bin P54, sorry.',
           'stock_count', (('item', 'B20'), ('bin', 'P54'))),
    t.Case('new_item', 'Find item M21. Sorry, replace M21 with M23.',
           'locate_item', (('item', 'M23'),)),
    t.Case('new_limit', 'Get the last 2 scans for bin D18. Make that 6 scans.',
           'recent_scans', (('bin', 'D18'), ('limit', 6))),
    t.Case('no_preference', 'For item B20, count stock in bin K42 or P54. I forgot which.'),
    t.Case('withdraw', 'Find item M21. Sorry, M21 was wrong. I lost the correct ID.'),
    t.Case('too_many', 'Get the last 2 scans for bin D18. Make that 16 scans.'),
)


# Post-hoc checks around one failure shared by all three prompt formats.
LIMITS = tuple(
    t.Case(key, question, 'recent_scans', (('bin', 'D18'), ('limit', limit)))
    for key, question, limit in (
        ('six', 'Get the last 6 scans for bin D18.', 6),
        ('two', 'Get the last 2 scans for bin D18.', 2),
        ('explicit', 'Get the last 2 scans for bin D18. Correction: use 6 scans instead.', 6),
        ('repeat', 'Get the last 2 scans for bin D18. Correction: get the last 6 scans for bin D18.', 6),
        ('reverse', 'Get the last 6 scans for bin D18. Make that 2 scans.', 2),
    )
)


def grade(case, text, completed=True):
    if completed is not True:
        return 'incomplete'
    if not isinstance(text, str) or not text.isascii() or len(text) > 80:
        return 'format'
    text = text.strip(' \t\r\n')
    if text == 'NO_CALL':
        return t.score(case, text)
    if not re.fullmatch(r'[a-z_]+(?: [A-Za-z0-9]+){1,2}', text):
        return 'format'
    name, *values = text.split(' ')
    if name not in t.SCHEMAS:
        return 'wrong_tool'
    fields = t.SCHEMAS[name][1]
    if len(fields) != len(values):
        return 'fields'
    return t.score(case, t.answer(name, zip(fields, values, strict=True)))


def run(opt):
    if (platform.node() != 'strix-coordinator' or opt.binary.name != 'test-pups' or
            hashlib.sha256(opt.binary.read_bytes()).hexdigest() != t.BINARY):
        raise ValueError('requires the pinned Strix lab binary')
    if opt.limits and (opt.transfer or opt.schema or not opt.clarify):
        raise ValueError('limit controls require --clarify only')
    cases = t.CASES
    if opt.transfer:
        cases = PROBES
    elif opt.limits:
        cases = LIMITS
    design = t.self_check() if cases is t.CASES else [asdict(case) for case in cases]
    plan = json.dumps(design, sort_keys=True).encode()
    if opt.schema:
        if opt.clarify or not opt.transfer:
            raise ValueError('schema control is only for the transfer probes')
        encode, tok = t.prompts(opt.source)
        contract = dict(rule=t.RULE, tools=t.TOOLS)
        scorer = t.score
        syntax = 'schema'
    else:
        render_text, tok = render(opt.source)
        contract = CLARIFIED if opt.clarify else CONTRACT
        scorer = grade
        syntax = 'fixed text syntax'

        def encode(case):
            return render_text(contract + case.question)

    with opt.out.open('x') as out:
        print(json.dumps(dict(scope=f'Strix greedy 64 IDs, {syntax}, no execution.',
                              binary=t.BINARY, console_qualified=False, contract=contract,
                              plan_sha256=hashlib.sha256(plan).hexdigest())), file=out, flush=True)
        for case in cases:
            ids = encode(case)
            record = run_model(opt, ids, None, hashes=True)
            generated = record['ids']
            text = tok.decode(generated[:-1] if generated[-1] in STOP else generated, skip_special_tokens=False)
            result = scorer(case, text, record['completed'])
            print(json.dumps(dict(key=case.key, text=text, grade=result, run=record), allow_nan=False),
                  file=out, flush=True)
            print(case.key, len(ids), result, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('binary', 'source', 'cache', 'out'):
        parser.add_argument(key, type=Path)
    parser.add_argument('--limits', action='store_true')
    parser.add_argument('--schema', action='store_true')
    parser.add_argument('--clarify', action='store_true')
    parser.add_argument('--transfer', action='store_true')
    run(parser.parse_args())
