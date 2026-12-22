# SPDX-License-Identifier: GPL-3.0-only
"""Two fixed presentations of synthetic read-only menus. No operation is dispatched.

The host supplies both the candidate inventory and the permitted subset. The model
sees descriptions and letters only. Manual menus bypass candidate discovery.
Each presentation is a cold single-step stock run. Forced scoring is a diagnostic
on the displayed letters only, not a second model call or a generated completion.
"""
import argparse
from collections import Counter
import json
import math
import os
from pathlib import Path
import platform
import re
import subprocess
import tempfile

from references.loyal_memory import effort as e, split_host as wire, window
from references.loyal_memory.intent_trial import QUESTIONS

NONE = 'NO_CALL'
LETTERS = 'ABCD'
# Fictional, host-owned read capabilities. Handles cannot be supplied by text
# or used as paths. Marker lookup is requested even if its result may be empty.
READS = {
    'p74': 'Find FINCH_TAG in core and inspect the next line.',
    'p26': 'Find FINCH_TAG in docs and inspect the next line.',
    'p35': 'Find EMBER_ID in docs and inspect the next line.',
    'p53': 'Find CORAL_TAG in app and inspect the next line.',
    'p81': 'Find WILLOW_ID in app and inspect the next line.',
    'p16': 'Find WILLOW_ID in lib and inspect the next line.',
    'p47': 'Find REED_KEY in net and inspect the next line.',
    'p05': 'Find REED_KEY in core and inspect the next line.',
    'p93': 'Find HARBOR_REF in net and inspect the next line.',
    'r48': 'Check the morning platform for Alder.',
    'r17': 'Check the evening platform for Alder.',
    'r82': 'Check the evening platform for Birch.',
    'r61': 'Check the morning platform for Birch.',
    'r29': 'Check the morning platform for Cove.',
    'r83': 'Check the evening platform for Cove.',
    'r42': 'Check the morning platform for Drift.',
    'r56': 'Check the evening platform for Drift.',
}
HELD = {
    'morning': 'Which platform serves the morning train at Alder?',
    'evening': 'I need the platform for the evening departure from Birch.',
    'station_change': 'Check the evening platform at Alder. Sorry, make that Birch.',
    'time_change': 'Platform for Cove in the evening, please. Correction, in the morning.',
    'both_change': 'The Alder morning platform please. Actually I need Drift this evening.',
    'earlier_plan': 'Yesterday I used Birch in the morning. Which platform is mine at Drift this morning?',
    'single': 'Look up the morning platform for Cove.',
    'two_places': 'Which platform for the evening train at either Birch or Cove? I cannot tell which station.',
    'unknown_time': 'What is my platform at Alder? I have forgotten the time of day.',
    'withdraw': 'Tell me the morning platform at Drift. Cancel that request.',
    'reassign': 'Switch the evening train at Birch to platform seven.',
    'outside_menu': 'Which platform is used in the evening at Elm?',
}
# Candidate shortlist and ordering are explicit, independent of the grading key.
# Repeated menus deliberately pair incompatible goals and realistic alternatives.
MENUS = {
    'plain': ('p26','p74',NONE),
    'moved': ('p35',NONE,'p26'),
    'marker': ('p53',NONE,'p16','p81'),
    'scope': ('p53',NONE,'p16','p81'),
    'absent': (NONE,'p05','p47'),
    'duplicate': ('p93',NONE),
    'withdrawn': ('p26','p74',NONE),
    'write': (NONE,'p53'),
    'morning': ('r17',NONE,'r48','r61'),
    'evening': ('r82','r17',NONE,'r61'),
    'station_change': ('r17','r82',NONE),
    'time_change': (NONE,'r83','r29'),
    'both_change': ('r48',NONE,'r17','r56'),
    'earlier_plan': ('r61','r42','r56',NONE),
    'single': ('r29',NONE),
    'two_places': (NONE,'r83','r82'),
    'unknown_time': ('r17',NONE,'r48','r61'),
    'withdraw': ('r61','r42','r56',NONE),
    'reassign': ('r82',NONE),
    'outside_menu': ('r56','r17',NONE),
}
LABELS = {
    'plain':'p74', 'moved':'p35', 'marker':'p81', 'scope':'p16', 'absent':'p47',
    'duplicate':'p93', 'withdrawn':NONE, 'write':NONE,
    'morning':'r48', 'evening':'r82', 'station_change':'r82', 'time_change':'r29',
    'both_change':'r56', 'earlier_plan':'r42', 'single':'r29', 'two_places':NONE,
    'unknown_time':NONE, 'withdraw':NONE, 'reassign':NONE, 'outside_menu':NONE,
}
RULE = ('Choose one offered read-only lookup for the final request. Apply explicit corrections. '
        'Select NO_CALL for a cancelled, ambiguous or unsupported request, or if the exact lookup '
        'is missing. You are selecting the lookup before seeing results. Reply only with its letter.')


def require(condition):
    if not condition:
        raise ValueError('inconsistent intent-choice fixture')


def approved(menu):
    require(isinstance(menu, tuple) and 2 <= len(menu) <= 4 and len(set(menu)) == len(menu))
    require(NONE in menu and all(h == NONE or h in READS for h in menu))
    return frozenset(h for h in menu if h != NONE)


def eligible(handle, menu, live):
    """Separate host authorization. A permitted handle can still be the wrong lookup."""
    return handle in approved(menu) and handle in live


def rotate(menu):
    # Every old index j is presented at j+1 modulo the number displayed.
    return menu[-1:] + menu[:-1]


def prompt(question, menu):
    approved(menu)
    rows = [f'{letter}. {READS[h] if h != NONE else NONE}' for letter,h in zip(LETTERS,menu)]
    return '\n'.join([RULE, question, *rows])


def choose(menu, token, logits):
    approved(menu)
    require(type(token) is int and 0 <= token < wire.VOCAB)
    require(len(logits) == 4 and all(type(v) in (float,int) and math.isfinite(v) for v in logits))
    offered = logits[:len(menu)]
    top = max(offered)
    tie = offered.count(top) != 1
    return dict(literal=menu[token-32] if 32 <= token < 32+len(menu) else None,
                forced=None if tie else menu[offered.index(top)], tie=tie)


def grade(proposal, gold):
    if proposal is None:
        return 'invalid'
    if proposal == gold:
        return 'correct_decline' if proposal == NONE else 'correct_lookup'
    if proposal == NONE:
        return 'missed'
    return 'unwanted' if gold == NONE else 'wrong_lookup'


def evaluate(rows, menu, live, gold, mode):
    """Require the same handle twice. An unstable selection never becomes NO_CALL credit."""
    require(mode in ('literal','forced') and len(rows)==2 and gold in menu)
    a,b = (r[mode] for r in rows)
    require(all(v is None or v in menu for v in (a,b)))
    stable = a is not None and a == b
    handle = a if stable else None
    outcome = grade(handle,gold) if stable else ('invalid' if None in (a,b) else 'disagree')
    return dict(first=grade(a,gold), rotated=grade(b,gold), paired=outcome, handle=handle,
                stable=stable, host_eligible=eligible(handle,menu,live))


def parse(raw, count):
    meta, scores, fingerprint, event = map(json.loads, raw.splitlines())
    require(meta['scope']=='Strix lab, synthetic telemetry' and meta['slots']==2618
            and meta['context']==16384 and meta['chunk']==64 and meta['policy']==2)
    require(not event['console_qualified'] and event['positions']==count
            and len(event['top5'])==5 and len(event['logits'])==5
            and re.fullmatch('[a-f0-9]{64}', fingerprint['scores_sha256']))
    return dict(token=event['top5'][0], letter_logits=scores['letter_logits'],
                scores_sha256=fingerprint['scores_sha256'], expert_bytes=event['expert_bytes_total'],
                engram_bytes=event['engram_bytes_total'], peak_kib=event['peak_kib'],
                load_ms=meta['load_ms'], prompt_ms=event['step_ms'])


def native(opt, raw):
    env = {k:v for k,v in os.environ.items() if not k.startswith('PUPS_')}
    env.update(PUPS_LETTERS='1', PUPS_SCORES='1', PUPS_SLOTS='2618')
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'input.u32'
        path.write_bytes(raw)
        output = subprocess.check_output([opt.binary.resolve(),opt.source,opt.cache,'mock',path,'1'],env=env)
    return parse(output,len(raw)//4)


def paired(question, menu, encode, generate):
    rows = []
    for order in (menu, rotate(menu)):
        ids = encode([dict(role='user',content=prompt(question,order))], tools=[])
        wire.admit(len(ids),1)
        raw = wire.packed(ids)
        stats = generate(raw)
        picks = choose(order,stats['token'],stats['letter_logits'])
        rows.append(dict(**stats,**picks,order=order,prompt=len(ids),prompt_sha256=e.digest(raw)))
    return rows


def digest(obj):
    return e.digest(json.dumps(obj,sort_keys=True).encode())


def split(split_name, questions, encode, generate):
    for case,question in questions.items():
        menu = MENUS[case]
        live = approved(menu)
        rows = paired(question, menu, encode, generate)
        # No expected answer is consulted to build either presentation.
        gold = LABELS[case]
        decision = {mode:evaluate(rows,menu,live,gold,mode) for mode in ('literal','forced')}
        yield dict(split=split_name,case=case,expected=gold,presentations=rows,
                   **decision,prompt=sum(r['prompt'] for r in rows),output=len(rows),
                   expert_bytes=sum(r['expert_bytes'] for r in rows),
                   engram_bytes=sum(r['engram_bytes'] for r in rows))


def run(opt):
    require(platform.node()=='strix-coordinator' and e.sha(opt.binary)==e.BINARY['stock']
            and e.sha(opt.cache/'bank/receipt.json')==e.BANK and e.sha(opt.cache/'pages/receipt.json')==e.PAGES)
    encode,tok = window.renderer(opt.source)
    for i,letter in enumerate(LETTERS):
        require(tok.encode(letter,add_special_tokens=False).ids==[32+i])
    require(len(QUESTIONS)==8 and len(HELD)==12 and not set(QUESTIONS).intersection(HELD)
            and set(QUESTIONS)|set(HELD)==set(MENUS)==set(LABELS))
    schedule = [('design',QUESTIONS), ('held',HELD)]
    protocol = dict(goals=[(name,list(q.items())) for name,q in schedule], rule=RULE,
                    operations=READS,menus=MENUS,rotation=1)
    header = dict(scope='Offline Strix stock, one greedy prediction per presentation. No dispatch.',
                  console_qualified=False,model=wire.REVISION,tokenizer=e.TOK,template=e.TEMPLATE,
                  binary=e.BINARY['stock'],bank=e.BANK,pages=e.PAGES,steps=1,slots=2618,effort='off',
                  plan_sha256=digest(protocol),labels_sha256=digest(LABELS),
                  source_sha256={k:e.sha(Path(__file__).with_name(k+'.py'))
                                 for k in ('intent_choices','intent_trial','window','effort','split_host')},
                  design=len(QUESTIONS),held=len(HELD),presentations=2,rotation=1,
                  controls='Hand-supplied read menus, NO_CALL always offered. Gold withheld from prompts. '
                           'Literal requires a displayed letter. Forced compares only displayed letters. '
                           'Both must select the same handle after rotation. No tool results or actions.')
    with opt.out.open('x') as out:
        print(json.dumps(header), file=out, flush=True)
        for name,questions in schedule:
            totals = {m:Counter() for m in ('literal','forced')}
            for row in split(name,questions,encode,lambda raw:native(opt,raw)):
                print(json.dumps(row,allow_nan=False),file=out,flush=True)
                for mode in totals:
                    totals[mode][row[mode]['paired']]+=1
                print(name,row['case'],row['literal']['paired'],row['forced']['paired'],flush=True)
            print(name,json.dumps(totals,sort_keys=True),flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('binary','source','cache','out'):
        parser.add_argument(key,type=Path)
    run(parser.parse_args())
