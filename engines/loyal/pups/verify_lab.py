# SPDX-License-Identifier: GPL-3.0-only
"""Greedy block verification on real Loyal v2. This harness dispatches no tools."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import tempfile

from .layer_lab import MIB, SLOT, AVAILABLE, sha, check
from references.loyal_memory import effort as e, fit_data, procedure_warm, split_host

BINARY = 'b9356338114d897374a78721db7805ed48d4a1dadfda623f8c6d6fd4f1516a11'
RELEASE = '567c530d5843e4ef583147df2106f03ea63de573a50a9a146d50a33182213ad6'
JOINT = '93cb922479f529024604ec0aeda475845e9e653f643d577d65587dd532d3910b'
ARCHIVE = Path(__file__).resolve().parents[3] / 'qualification/evidence/2026-12-21/loyal'
STEP = 40*256
SOURCES = {'off':'stock', 'low':'stock', 'specialist':'held-stock'}
MODES = ('serial','tags','copy','early','partial')


def cases(name):
    archive = ARCHIVE/'effort'/(SOURCES[name]+'.jsonl')
    header,*body = map(json.loads,archive.read_bytes().splitlines())
    effort = 'low' if name=='low' else 'off'
    records = [r for r in body if r['effort']==effort]
    check(not header['console_qualified'] and header['variant']=='stock' and header['seed'] is None)
    suite = fit_data.cases('test') if name=='specialist' else e.CASES
    check(len(records)==len(suite) and all(r['case']==c.key and r['output']<=64
                                           for r,c in zip(records,suite,strict=True)))
    return suite,records,effort,sha(archive)


def files(name,folder):
    encode,tok=e.render(Path('../source'))
    # Pin every proposed tag to the real tokenizer. These are suggestions,
    # never forced IDs. The inputs below include no answer or expected action.
    for text,ids in (
        ('<tool_call>\n<function=read>\n<parameter=file_path>\n',
         [248058,198,27,1628,86779,29,198,27,15704,57242,2551,29,198]),
        ('<tool_call>\n<function=grep>\n<parameter=pattern>\n',
         [248058,198,27,1628,35931,9699,29,198,27,15704,28,13927,29,198]),
        ('\n</parameter>\n<parameter=',[198,510,15704,29,198,27,15704,28]),
        ('\n</parameter>\n</function>\n</tool_call>',[198,510,15704,29,198,510,1628,29,198,248059])):
        check(tok.encode(text,add_special_tokens=False).ids==ids)
    suite,records,effort,_=cases(name)
    prompts=[encode(case,effort) for case in suite]
    shared,_=procedure_warm.boundary(prompts)
    paths=[]
    for i,(prompt,ref) in enumerate(zip(prompts,records,strict=True)):
        split_host.admit(len(prompt),64)
        raw=split_host.packed(prompt)
        check(len(prompt)==ref['prompt'] and e.digest(raw)==ref['prompt_sha256'])
        path=folder/f'{i}.u32'
        path.write_bytes(raw)
        paths.append(path)
    return shared,paths


def rank_order(stream,n):
    """Take a block of layer-ordered ranks and return one complete row per token."""
    check(1<=n<=64)
    raw=stream.read(n*STEP)
    check(len(raw)==n*STEP)
    if n==1:
        return raw
    return b''.join(raw[p:p+256] for t in range(n) for layer in range(40)
                    for p in [(layer*n+t)*256])


def checked_blocks(stream,blocks,output,mode,cap=64):
    """Discard unconsumed proposals and require exact replay of all consumed positions."""
    check(1<=output<=cap<=64)
    actual=bytearray()
    rewind=matches=guessed=failed=0
    for width,advance,replay in blocks:
        check(1<=advance<=width<=9 and
              replay==(advance if advance<width else 0))
        check(mode!=0 or width==1)
        check(len(actual)//STEP+width<cap)
        chunk=rank_order(stream,width)[:advance*STEP]
        if replay:
            check(rank_order(stream,replay)==chunk)
            rewind+=replay
            failed+=1
        actual.extend(chunk)
        matches+=advance-1
        guessed+=width-1
    check(len(actual)==(output-1)*STEP)
    return bytes(actual),dict(matches=matches,offered=guessed,rejected_blocks=failed,
                              rewound=rewind,blocks=len(blocks),executed=len(blocks)+guessed+rewind)


def read_run(path,refs,n,mode,slots=2048,grouped=False,cap=64):
    head,*jobs=map(json.loads,path.read_bytes().splitlines())
    check(not head['console_qualified'] and head['prefix']==n and head['cap']==cap and 1<=cap<=64 and
          head['slots']==slots and head['mode']==mode and len(jobs)==len(refs))
    chunks=((n or refs[0]['prompt'])+63)//64
    workspace=(12*min(8,chunks)+8) if grouped else 0
    check(head['extra']==MIB*(2*chunks+4+84+68*bool(n)+workspace) and
          head['extra']+3440*MIB+slots*SLOT<=AVAILABLE)
    check(head['prefix_expert_bytes']%SLOT==0)
    with path.with_suffix('.ranks').open('rb') as stream:
        prefix=stream.read(n*STEP)
        check(len(prefix)==n*STEP)
        for i,(r,ref) in enumerate(zip(jobs,refs,strict=True)):
            check(r['job']==i and r['prompt']==ref['prompt'] and
                  r['positions']==r['prompt']+r['output']-1 and
                  1<=r['output']==ref['output']<=cap and r['stop']==ref['terminated'] and
                  r['scores_sha256']==ref['scores_sha256'])
            prompt=stream.read((r['prompt']-n)*STEP)
            check(len(prompt)==(r['prompt']-n)*STEP)
            tail,stats=checked_blocks(stream,r.pop('blocks'),r['output'],mode,cap)
            check(stats['matches']==r.pop('proposed_matches') and
                  stats['rejected_blocks']==r.pop('rejections'))
            for part in ('prefill','decode'):
                check(r[part]['expert_bytes']%SLOT==0 and r[part]['page_bytes']%4096==0)
            r.update(**stats,case=ref['case'],grade=ref['grade'],prompt_sha256=ref['prompt_sha256'],
                     ranks_sha256=hashlib.sha256(prompt+tail).hexdigest())
            if 'rank_sha256' in ref:
                check(r['ranks_sha256']==ref['rank_sha256'])
        check(not stream.read(1))
    return dict(**head,jobs=jobs,prefix_ranks_sha256=hashlib.sha256(prefix).hexdigest(),
                trial_sha256=sha(path),raw_ranks_sha256=sha(path.with_suffix('.ranks')))


def single(length,mode,path):
    source=ARCHIVE/f'layer/check-{length}.json'
    d=json.loads(source.read_bytes())
    ref,=(row for row in d['results'] if row['name']=='layer')
    check(sha(Path('../stripe')/f'{length}.u32')==d['input_sha256'])
    records=[dict(case='log',prompt=length,output=ref['feedback']+1,grade='pass',terminated=True,
                  scores_sha256=ref['scores_sha256'],prompt_sha256=d['input_sha256'],
                  rank_sha256=ref['raw_ranks_sha256'])]
    doc=read_run(path,records,0,mode,1920 if length==16320 else 2048)
    row=doc['jobs'][0]
    check(row['prefill']['expert_bytes']==ref['cold_floor']*SLOT)
    doc.update(panel='log',reference_sha256=sha(source),binary=BINARY)
    return doc


def combine(name,paths,dest):
    check(platform.node()=='strix-coordinator' and sha(Path('test-verify'))==BINARY)
    if name=='log':
        reports=[single(443,i,p.with_suffix('.jsonl')) for i,p in enumerate(paths)]
    else:
        _,refs,_,source=cases(name)
        reports=[]
        for i,p in enumerate(paths):
            doc=read_run(p.with_suffix('.jsonl'),refs,374,i)
            doc.update(panel=name,reference_sha256=source,binary=BINARY)
            check(doc==json.loads(p.with_suffix('.json').read_bytes()))
            reports.append(doc)
    check(len(reports)==(5 if name=='log' else 3))
    for doc in reports:
        check(doc['prefix_ranks_sha256']==reports[0]['prefix_ranks_sha256'])
        check(doc['prefix_expert_bytes']==reports[0]['prefix_expert_bytes'])
        for orig,row in zip(reports[0]['jobs'],doc['jobs'],strict=True):
            check(all(orig[key]==row[key] for key in ('prompt_sha256','scores_sha256',
                                                      'ranks_sha256','positions','stop','grade','case')))
    with dest.open('x') as out:
        print(json.dumps(reports,indent=2,allow_nan=False),file=out)


def panel(binary,name,mode,dest):
    expected={'test-verify':BINARY,'test-release':RELEASE,'test-joint':JOINT}[binary.name]
    check(platform.node()=='strix-coordinator' and sha(binary)==expected and
          sha(Path('../bank/receipt.json'))==e.BANK and sha(Path('../pages/receipt.json'))==e.PAGES)
    check(not dest.with_suffix('.json').exists())
    with tempfile.TemporaryDirectory(dir='.') as tmp:
        n,paths=files(name,Path(tmp))
        _,refs,_,source=cases(name)
        if name!='specialist':
            ctrl=json.loads((ARCHIVE/f'effort/reuse-{name}-six.json').read_bytes())
            check(ctrl['prefix']==n)
            for ref,prior in zip(refs,ctrl['queries'],strict=True):
                check(ref['scores_sha256']==prior['scores_sha256'])
                ref['rank_sha256']=prior['rank_sha256']
        with dest.with_suffix('.jsonl').open('xb') as out,dest.with_suffix('.ranks').open('xb') as err:
            proc=subprocess.run([binary.resolve(),'../source','..','mock',str(n),'64','2048',str(mode),*paths],
                                env={'PUPS_RANKS':'1'},stdout=out,stderr=err)
            check(proc.returncode==0)
    doc=read_run(dest.with_suffix('.jsonl'),refs,n,mode,grouped=expected==JOINT)
    doc.update(panel=name,reference_sha256=source,binary=expected)
    with dest.with_suffix('.json').open('x') as out:
        print(json.dumps(doc,indent=2,allow_nan=False),file=out)
    print(name,mode,len(refs),sum(r['output'] for r in doc['jobs']),
          sum(r['matches'] for r in doc['jobs']),sum(r['rejected_blocks'] for r in doc['jobs']),
          round(sum(r['decode']['ms'] for r in doc['jobs'])),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('name',choices=SOURCES)
    p.add_argument('mode',type=int,choices=(0,1,2))
    p.add_argument('dest',type=Path)
    choices=p.add_mutually_exclusive_group()
    choices.add_argument('--release',action='store_true',help='return layer slots to suffix admission')
    choices.add_argument('--joint',action='store_true',help='also group prefix projection and use four-row tiles')
    opt=p.parse_args()
    panel(Path('test-joint' if opt.joint else 'test-release' if opt.release else 'test-verify'),
          opt.name,opt.mode,opt.dest)
