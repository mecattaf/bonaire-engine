# SPDX-License-Identifier: GPL-3.0-only
"""Compare exact project-prefix reuse with one shared root on the same recorded jobs."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import tempfile

from . import compact, panel
from .run import PLAN
from engines.loyal.pups import verify_lab as v, wave_lab as w
from engines.loyal.pups.layer_lab import AVAILABLE, SLOT, MIB, check, sha
from references.loyal_memory import split_host

PIN='1fe064420ad05c42358daba7f875e1d128033a4c9f11cf015720effe5bf0c830'
COMPACT='103a77d50920a74ff29be2382b45eb3c713a7ef9915111e850876fab1522e58b'
SLOTS=1920


def common(ids):
    check(len(ids)==4 and min(map(len,ids))>1)
    return next((i for i,r in enumerate(zip(*ids)) if len(set(r))>1),
                min(map(len,ids))-1)


def canonical(data,n):
    """Chunk-major sets of 40 layers, including the final short chunk, to token order."""
    check(len(data)==n*v.STEP)
    return b''.join(data[p:p+256]
                    for pos in range(0,n,64)
                    for length in [min(n-pos,64)]
                    for t in range(length) for layer in range(40)
                    for p in [pos*v.STEP+(layer*length+t)*256])


def prior_ranks(path,ref,n):
    raw=path.with_suffix('.ranks')
    check(sha(raw)==ref['raw_ranks_sha256'] and sha(path)==ref['trial_sha256'])
    rows=[]
    with raw.open('rb') as stream:
        prefix=stream.read(n*v.STEP)
        check(hashlib.sha256(prefix).hexdigest()==ref['prefix_rank_sha256'])
        for r in ref['jobs']:
            length=r['prompt']-n
            data=stream.read(length*v.STEP)
            tail=stream.read((r['output']-1)*v.STEP)
            check(hashlib.sha256(data+tail).hexdigest()==r['rank_sha256'])
            rows.append(hashlib.sha256(canonical(data,length)+tail).hexdigest())
        check(not stream.read(1))
    return rows


def prefix_digest(path,n):
    """Normalize layer-major prefix rankings to the original 64-ID chunk order."""
    with path.with_suffix('.ranks').open('rb') as stream:
        raw=stream.read(n*v.STEP)
    check(len(raw)==n*v.STEP)
    return hashlib.sha256(b''.join(
        raw[p:p+min(64,n-pos)*256] for pos in range(0,n,64)
        for layer in range(40) for p in [(layer*n+pos)*256])).hexdigest()


def inspect(path,ref,ids,n,mode,original,slots=SLOTS):
    head,*records,footer=map(json.loads,path.read_bytes().splitlines())
    chunks=(n+63)//64
    extra=(2*chunks+4+84+68+228+68+12*max(4,min(8,chunks))+8)*MIB
    check(not head['console_qualified'] and head['prefix']==n and head['cap']==64 and
          head['slots']==slots and head['extra']==extra and head['mode']==mode and
          extra+3440*MIB+slots*SLOT<=AVAILABLE)
    canon=prior_ranks(original,ref,n)
    groups=[]
    jobs=[]
    records=iter(records)
    with path.with_suffix('.ranks').open('rb') as stream:
        prefix=stream.read(n*v.STEP)
        check(prefix_digest(path,n)==ref['prefix_rank_sha256'])
        for start in range(0,len(ids),4):
            cut=common(ids[start:start+4])
            headrow,row=next(records),next(records)
            check(headrow['cut']==cut and headrow['start']==row['start']==start and
                  row['count']==4 and 0<cut-n<=128)
            groups.append(dict(**row,project=headrow['project'],cut=cut))
            project=canonical(stream.read((cut-n)*v.STEP),cut-n)
            suffixes=w.unpack(stream,[len(r)-cut for r in ids[start:start+4]])
            for i,raw in enumerate(suffixes,start):
                job=next(records)
                base=ref['jobs'][i]
                check(job['job']==i and job['prompt']==len(ids[i])==base['prompt'] and
                      job['positions']==job['prompt']+job['output']-1 and
                      job['scores_sha256']==base['scores_sha256'] and job['output']==base['output'] and
                      job['stop']==base['terminated'] and job['peak_kib']*1024+432*MIB<=AVAILABLE)
                feedback,stats=v.checked_blocks(stream,job.pop('blocks'),job['output'],mode)
                rank=hashlib.sha256(project+canonical(raw,len(ids[i])-cut)+feedback).hexdigest()
                check(rank==canon[i] and stats['matches']==job.pop('proposed_matches') and
                      stats['rejected_blocks']==job.pop('rejections'))
                jobs.append(dict(**job,**stats,case=base['case'],canonical_sha256=rank,
                                 prompt_sha256=base['prompt_sha256']))
        check(not stream.read(1) and next(records,None) is None)
    return dict(**head,groups=groups,jobs=jobs,trial_sha256=sha(path),misses_sha256=footer['misses_sha256'],
                raw_ranks_sha256=sha(path.with_suffix('.ranks')),prefix_ranks_sha256=hashlib.sha256(prefix).hexdigest())


def totals(doc,nested):
    rows=doc['jobs']
    work=[r['decode'] for r in rows]
    n=doc['prefix']
    prompt=n+sum(r['prompt']-n for r in rows)
    ms=doc['prefix_ms']
    if nested:
        for g in doc['groups']:
            work.extend([g['project'],g['suffixes']])
            prompt-=3*(g['cut']-n)
        ms+=sum(r['restore_ms'] for r in rows)
    else:
        work.extend(r['prefill'] for r in rows)
    sizes=[doc['prefix_expert_bytes']]+[r['expert_bytes'] for r in work]
    check(all(s>=0 and s%SLOT==0 for s in sizes))
    return dict(prompt_positions=prompt,predictions=sum(r['output'] for r in rows),
                fills=sum(sizes)//SLOT,peak_kib=max(r['peak_kib'] for r in rows),
                measured_ms=round(ms+sum(r['ms'] for r in work),3))


def run(fmt,arm,part,nested,execute,maximum=False):
    check(platform.node()=='strix-coordinator' and sha(Path('../bank/receipt.json'))==v.e.BANK and
          sha(Path('../pages/receipt.json'))==v.e.PAGES)
    native=fmt=='native'
    mode=int(native)
    original=Path(('panel-' if native else 'dev-compact-')+f'{arm}-{part}.jsonl')
    ref=json.loads(original.with_suffix('.json').read_bytes())
    check(ref['plan']==(PLAN if native else COMPACT) and ref['arm']==arm and ref['part']==part)
    ids,n,_=compact.inputs(panel,Path('../source'),fmt,arm)
    ids=ids[12*part:12*(part+1)]
    check(len(ids)==len(ref['jobs'])==12)
    for prompt,prior in zip(ids,ref['jobs'],strict=True):
        check(v.e.digest(split_host.packed(prompt))==prior['prompt_sha256'])
    binary=Path('test-nested' if nested else 'test-joint')
    pin=PIN if nested else v.JOINT
    check(sha(binary)==pin)
    schedule='nested' if nested else 'serial'
    path=Path(f"projects-{fmt}-{arm}-{part}-{schedule}.jsonl")
    slots=SLOTS
    if maximum:
        from .project_budget import budget
        lock=v.ARCHIVE/'calibration/project-budget.json'
        study=json.loads(lock.read_bytes())
        check(study['arm']==arm and sha(lock)==sha(Path('project-budget.json')))
        pair,=(p for p in study['pairs'] if p['format']==fmt and p['part']==part)
        prior=pair[schedule]
        control=path.with_suffix('.json')
        check(sha(control)==prior['receipt_sha256'] and budget(n,nested)==prior['memory'])
        expected=prior['maximum']
        slots=prior['memory']['maximum_slots']
        check(slots==expected['slots'])
        path=path.with_name('capacity-'+path.name)
    if execute:
        with tempfile.TemporaryDirectory(dir='.') as tmp:
            files=[]
            for i,prompt in enumerate(ids):
                f=Path(tmp)/f'{i}.u32'
                f.write_bytes(split_host.packed(prompt))
                files.append(f)
            with path.open('xb') as out,path.with_suffix('.ranks').open('xb') as ranks:
                subprocess.run([binary.resolve(),'../source','..','mock',str(n),'64',str(slots),
                                str(mode),*files],env={'PUPS_RANKS':'1'},stdout=out,stderr=ranks,check=True)
    if nested:
        result=inspect(path,ref,ids,n,mode,original,slots)
    else:
        result=v.read_run(path,ref['jobs'],n,mode,slots,True)
        check(prefix_digest(path,n)==ref['prefix_rank_sha256'])
        for r,digest in zip(result['jobs'],prior_ranks(original,ref,n),strict=True):
            r['canonical_sha256']=digest
    result.update(binary=pin,format=fmt,nested=nested,arm=arm,part=part,source_sha256=sha(original.with_suffix('.json')),
                  totals=totals(result,nested))
    if maximum:
        check_capacity(result,json.loads(control.read_bytes()),expected)
        result['budget_sha256']=sha(lock)
    with path.with_suffix('.json').open('x') as out:
        print(json.dumps(result,indent=2,allow_nan=False),file=out)
    print(path.stem,result['totals'],flush=True)


def phase_fills(doc):
    values=dict(prefix=doc['prefix_expert_bytes'],project=0,suffix=0,
                feedback=sum(j['decode']['expert_bytes'] for j in doc['jobs']))
    if doc['nested']:
        for g in doc['groups']:
            values['project']+=g['project']['expert_bytes']
            values['suffix']+=g['suffixes']['expert_bytes']
    else:
        values['suffix']=sum(j['prefill']['expert_bytes'] for j in doc['jobs'])
    check(all(v>=0 and v%SLOT==0 for v in values.values()))
    return {k:v//SLOT for k,v in values.items()}


def check_capacity(result,control,expected):
    check(not result['console_qualified'] and result['slots']==expected['slots'] and
          result['slots']>control['slots']==SLOTS and
          result['totals']==totals(result,result['nested']) and
          result['totals']['fills']==expected['fills'] and phase_fills(result)==expected['phase_fills'])
    check(all(result[k]==control[k] for k in ('prefix_ranks_sha256','raw_ranks_sha256',
              'prefix','extra','mode','source_sha256','binary','format','arm','part','nested')))
    for row,prior in zip(result['jobs'],control['jobs'],strict=True):
        check(all(row[k]==prior[k] for k in ('case','prompt_sha256','canonical_sha256','scores_sha256',
                  'output','stop','matches','blocks','rejected_blocks','executed','rewound')))
        check(row['peak_kib']*1024+432*MIB<=AVAILABLE)
    if result['nested']:
        check(result['misses_sha256']==expected['u32_misses_sha256'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('fmt',choices=('native','compact'))
    p.add_argument('arm',choices=panel.ARMS)
    p.add_argument('part',type=int,choices=(0,1))
    p.add_argument('--nested',action='store_true')
    p.add_argument('--run',action='store_true')
    p.add_argument('--maximum',action='store_true')
    args=p.parse_args()
    run(args.fmt,args.arm,args.part,args.nested,args.run,args.maximum)
