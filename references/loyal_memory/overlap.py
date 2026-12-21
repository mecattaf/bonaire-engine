"""Fictional subject keys, exact n-grams, physical row collisions and state dependencies."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import numpy as np

from references.loyal_calculator import pinned, TEMPLATE, TOK
from references.loyal_dialect import metadata, ngram_ids, EOS
from references.loyal_facts import NAMES, active

# Fixed before measuring. Same word count within each pair of subjects.
SUFFIX = ("", "", " Labs", " Labs", " River Studio", " River Studio",
          "", "", " Works", " Works", " Valley Company", " Valley Company")


def fixtures():
    for i,stem in enumerate(NAMES):
        name = stem+SUFFIX[i]
        location = active(i,1)
        for group, mention, text in (
            ("source",name,"The headquarters of {} are in "+location+"."),
            ("mapping",name,"Our directory lists {} in "+location+"."),
            ("query",name,"Where is {} based?"),
            ("first",name,"{} operates from which city?"),
            ("near","Zun"+stem[3:]+SUFFIX[i],"Which city did {} move to?"),
            ("other","Kemperton"+str(i),"Name the artist who made the {} poster.")):
            yield dict(subject=i,kind=group,mention=mention,content=text.format(mention))


def render(source):
    from tokenizers import Tokenizer
    from jinja2 import Environment
    tok = Tokenizer.from_str(pinned(source/"tokenizer.json",TOK))
    template = Environment().from_string(pinned(source/"chat_template.jinja",TEMPLATE))
    def encode(f):
        prompt = template.render(messages=[dict(role="user",content=f["content"])],
                                 tools=[],enable_thinking=False,add_generation_prompt=True)
        if prompt.count(f["mention"])!=1:
            raise ValueError("ambiguous mention")
        start = prompt.index(f["mention"])
        end = start+len(f["mention"])
        enc = tok.encode(prompt,add_special_tokens=False)
        positions = [i for i,(l,r) in enumerate(enc.offsets) if l<end and r>start]
        if not positions or EOS in enc.ids:
            raise ValueError("missing mention or unsupported boundary")
        return dict(**f,ids=enc.ids,begin=positions[0],last=positions[-1],
                    text_sha256=sha256(prompt.encode()).hexdigest())
    return [encode(f) for f in fixtures()]


def key(ids, position, order):
    if not (0<=position<len(ids) and 2<=order<=4):
        raise ValueError("invalid suffix")
    return tuple(([EOS]*(order-1)+ids[max(0,position-order+1):position+1])[-order:])


def coverage(hits, target):
    if not hits:
        return "miss"
    if target not in hits:
        return "foreign_only"
    return "only_target" if len(hits)==1 else "target_and_foreign"


def measure(samples, params, orders, locations="last", exclusive=False):
    if not orders or set(orders)-{2,3,4} or locations not in ("last","span"):
        raise ValueError("invalid selection")
    buckets = defaultdict(set)
    addresses = defaultdict(set)
    scans = []
    for sample in samples:
        ids = sample["ids"]
        rows = ngram_ids(ids,*params)
        scan = []
        for pos,heads in enumerate(rows):
            items = {}
            for n in orders:
                k = key(ids,pos,n)
                seen = tuple(map(int,heads[8*(n-2):8*(n-1)])) if n<=3 else ()
                items[k] = seen
                start = sample["begin"] if locations=="span" else sample["last"]
                if start<=pos<=sample["last"] and sample["kind"] in ("source","mapping"):
                    buckets[k].add(sample["subject"])
                    for row in seen:
                        addresses[row].add(k)
            scan.append(items)
        scans.append(scan)
    selected = {k:v for k,v in buckets.items() if not exclusive or len(v)==1}
    totals = defaultdict(Counter)
    results = []
    collision_events = 0
    for sample,scan in zip(samples,scans,strict=True):
        hits = {}
        row_hits = set()
        for pos,items in enumerate(scan):
            for k,rows in items.items():
                for owner in selected.get(k,()):
                    hits.setdefault(owner,pos)
                for row in rows:
                    for seen in addresses.get(row,()):
                        if seen in selected:
                            row_hits.update(selected[seen])
                            collision_events += seen!=k
        own = sample["subject"] if sample["kind"] not in ("near","other") else -1
        kind = sample["kind"]
        totals[kind][coverage(hits,own)] += 1
        results.append(dict(subject=sample["subject"],kind=kind,
                            first_by_fact={str(k):v for k,v in sorted(hits.items())},
                            row_hits=sorted(row_hits)))
    return dict(orders=orders, locations=locations, exclusive=exclusive,
                selected_keys=len(selected), shared_keys=sum(len(v)>1 for v in buckets.values()),
                row_collision_events=collision_events, totals=totals, results=results)


def first_changed(results, changed):
    # Return the first input index whose activation would see a changed exact
    # tuple, irrespective of how much its value contributes after gating.
    return min((p for key,p in results["first_by_fact"].items() if int(key) in changed),
               default=None)


def study(samples,params):
    variants = {}
    for location in ("last","span"):
        for exclusive in (False,True):
            for orders in ([2,3],[2,3,4],[3],[4]):
                label = location+("-unique" if exclusive else "-all")+"-"+"".join(map(str,orders))
                variants[label] = measure(samples,params,orders,location,exclusive)
    return dict(scope="Pups lexical addresses, 12 fictional subjects, no edits, activations or training. "
                      "Order 4 is hypothetical. Exact matching scans the complete prompt.",
                console_qualified=False, tokenizer=TOK, template=TEMPLATE,
                samples=samples, variants=variants)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path)
    p.add_argument("out",type=Path)
    a = p.parse_args()
    _,params = metadata(a.source)
    result = study(render(a.source),params)
    with a.out.open("x") as f:
        json.dump(result,f,indent=2)
        f.write("\n")
