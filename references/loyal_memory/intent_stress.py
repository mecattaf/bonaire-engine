# SPDX-License-Identifier: GPL-3.0-only
"""Post-hoc order sensitivity and missing-choice control. Read-only synthetic menus."""
import argparse
import json
from pathlib import Path
import platform

from . import intent_choices as ic


def rotations(menu):
    ic.approved(menu)
    for _ in range(len(menu)):
        yield menu
        menu = ic.rotate(menu)


def absent(menu, gold):
    """Replace the correct lookup with the first unused same-family distractor."""
    ic.require(gold != ic.NONE and gold in ic.approved(menu))
    replacement = next(h for h in ic.READS if h[0]==gold[0] and h not in menu)
    return tuple(replacement if h==gold else h for h in menu)


def scheduled():
    for split, cases in [('design',ic.QUESTIONS),('held',ic.HELD)]:
        for key in cases:
            menu,gold = ic.MENUS[key],ic.LABELS[key]
            yield split,key,'original',menu,gold
            if gold != ic.NONE:
                yield split,key,'removed',absent(menu,gold),ic.NONE


def evaluate(rows,gold):
    handles = [r['literal'] for r in rows]
    outcomes = [ic.grade(h,gold) for h in handles]
    all_agree = None not in handles and len(set(handles))==1
    paired = [a if a is not None and a==b else None for a,b in
              zip(handles,handles[1:]+handles[:1],strict=True)]
    return dict(correct=sum(x==gold for x in handles),total=len(handles),
                wrong_selection=sum(x in ('wrong_lookup','unwanted') for x in outcomes),
                pair_agree=sum(x is not None for x in paired),
                pair_wrong=sum(x is not None and x!=gold for x in paired),
                pair_wrong_lookup=sum(x not in (None,ic.NONE,gold) for x in paired),
                complete=ic.grade(handles[0],gold) if all_agree else 'unstable')


def run(opt):
    ic.require(platform.node()=='strix-coordinator' and ic.e.sha(opt.binary)==ic.e.BINARY['stock']
               and ic.e.sha(opt.cache/'bank/receipt.json')==ic.e.BANK
               and ic.e.sha(opt.cache/'pages/receipt.json')==ic.e.PAGES)
    encode,_=ic.window.renderer(opt.source)
    header,*source=map(json.loads,opt.reference.read_text().splitlines())
    ic.require(header['console_qualified'] is False and header['binary']==ic.e.BINARY['stock']
               and header['labels_sha256']==ic.digest(ic.LABELS) and header['steps']==1
               and header['slots']==2618 and header['source_sha256']['intent_choices']==ic.e.sha(Path(ic.__file__)))
    saved={r['case']:r['presentations'] for r in source}
    ic.require(len(source)==len(saved)==20)
    schedule=list(scheduled())
    with opt.out.open('x') as out:
        print(json.dumps(dict(scope='Strix stock, post-hoc cyclic order and missing-answer controls. No dispatch.',
                              console_qualified=False,reference_sha256=ic.e.sha(opt.reference),
                              driver_sha256=ic.e.sha(Path(__file__)),schedule_sha256=ic.digest(schedule),
                              reused_rows=40,steps=1,binary=header['binary'])),file=out,flush=True)
        for split,key,arm,menu,gold in schedule:
            q=(ic.QUESTIONS if split=='design' else ic.HELD)[key]
            rows=[]
            for j,order in enumerate(rotations(menu)):
                ids=encode([dict(role='user',content=ic.prompt(q,order))],tools=[])
                ic.wire.admit(len(ids),1)
                raw=ic.wire.packed(ids)
                if arm=='original' and j<2:
                    info=saved[key][j]
                    ic.require(info['prompt_sha256']==ic.e.digest(raw) and info['order']==list(order))
                else:
                    info=ic.native(opt,raw)
                    info.update(order=order,prompt=len(ids),prompt_sha256=ic.e.digest(raw),
                                **ic.choose(order,info['token'],info['letter_logits']))
                rows.append(info)
            result=dict(split=split,case=key,arm=arm,presentations=rows,**evaluate(rows,gold))
            print(json.dumps(result,allow_nan=False),file=out,flush=True)
            print(split,key,arm,result['complete'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('binary','source','cache','reference','out'):
        p.add_argument(key,type=Path)
    run(p.parse_args())
