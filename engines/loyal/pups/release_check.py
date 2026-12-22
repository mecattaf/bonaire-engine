# SPDX-License-Identifier: GPL-3.0-only
"""Cross-check measured cache fills, router rankings and output scores against the frozen replay."""
import json
from pathlib import Path
import platform

from .verify_lab import ARCHIVE, BINARY, RELEASE, SLOT, SOURCES, cases, check, read_run, sha


def phases(doc):
    values={'prefix':doc['prefix_expert_bytes']}
    for i,r in enumerate(doc['jobs']):
        values[f'{i}.suffix']=r['prefill']['expert_bytes']
        values[f'{i}.feedback']=r['decode']['expert_bytes']
    check(all(v>=0 and v%SLOT==0 for v in values.values()))
    return {k:v//SLOT for k,v in values.items()}


def validate(orig,proposed,model):
    check(orig['binary']==BINARY and proposed['binary']==RELEASE)
    check(orig['trial_sha256']==model['trial_sha256'] and
          orig['raw_ranks_sha256']==model['raw_ranks_sha256'])
    for k in ('panel','prefix','cap','mode','extra','slots','prefix_ranks_sha256',
              'raw_ranks_sha256','reference_sha256'):
        check(orig[k]==proposed[k])
    for a,b in zip(orig['jobs'],proposed['jobs'],strict=True):
        check(all(a[k]==b[k] for k in ('prompt_sha256','case','positions','stop','scores_sha256',
                                       'ranks_sha256','output','rejected_blocks','rewound','executed',
                                       'blocks','matches','offered','grade')))
        for part in ('prefill','decode'):
            check(a[part]['page_bytes']==b[part]['page_bytes'])
    base=phases(orig)
    full=phases(proposed)
    check(base==model['results']['base']['phase_records'] and
          full==model['results']['full']['phase_records'])
    return dict(name=model['name'],phases=len(base),old_fills=sum(base.values()),
                new_fills=sum(full.values()),improved=sum(v<base[k] for k,v in full.items()),
                worse=sum(v>base[k] for k,v in full.items()))


def combine(folder):
    check(platform.node()=='strix-coordinator' and sha(Path('test-release'))==RELEASE)
    pred=ARCHIVE/'residency/replay.json'
    replay={r['name']:r for r in json.loads(pred.read_bytes())['panels']}
    summaries=[]
    reports=[]
    for name in SOURCES:
        _,refs,_,source=cases(name)
        orig=json.loads((folder/(name+'.json')).read_bytes())
        for mode in (0,1):
            key=f'{name}-{mode}'
            path=folder/('release-'+key+'.json')
            doc=read_run(path.with_suffix('.jsonl'),refs,374,mode)
            doc.update(panel=name,reference_sha256=source,binary=RELEASE)
            check(doc==json.loads(path.read_bytes()))
            summaries.append(validate(orig[mode],doc,replay[key]))
            reports.append(doc)
    return dict(scope='Shared Strix. Synthetic admission. Six prefix batches.',
                console_qualified=False,replay_sha256=sha(pred),summaries=summaries,reports=reports)


if __name__=='__main__':
    result=combine(Path('.'))
    with Path('release.json').open('x') as out:
        print(json.dumps(result,indent=2,allow_nan=False),file=out)
    print(result['summaries'])
