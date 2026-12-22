# SPDX-License-Identifier: GPL-3.0-only
"""Read only archived Strix results. No binaries, model loads or tool dispatch."""
from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from pathlib import Path
import re

from engines.loyal.plan import CONTEXT, REVISION, SLOT
from references.loyal_calculator import STOP, TEMPLATE, TOK
from references import loyal_facts as facts
from references.loyal_memory import bare, compact_calls as compact, effort, procedure, tool_eval as tools

ROOT = Path(__file__).resolve().parents[2]/'qualification/evidence/2026-12-21/loyal'
BRANCH = '761049d499559069874f11d485806a3175d1fc19cc7c1e15501527c26de1d503'
INVENTORY = ('compact', 'clarified', 'schema')


def require(condition):
    if not condition:
        raise ValueError('inconsistent stock replay evidence')


def fingerprint(spec):
    return sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest()


def records(n):
    return type(n) is int and n >= 0 and n % SLOT == 0


@dataclass(frozen=True)
class Job:
    name: str
    run: dict
    grade: str
    decline: bool = False
    text: str = ''

    @property
    def output(self):
        return len(self.run['ids']) if 'ids' in self.run else self.run['output']


def validate_job(job):
    r = job.run
    require(all(re.fullmatch('[a-f0-9]{64}', r[k]) for k in ('prompt_sha256','scores_sha256')))
    require(records(r['expert_bytes']) and r['expert_bytes'] and 0 < r['prompt'] <= CONTEXT-64
            and 1 <= job.output <= 64)
    if 'ids' in r:
        ids = r['ids']
        require(r['seed'] is None and r['completed'] is True and ids[-1] in STOP
                and all(type(i) is int and 0 <= i < 248320 and i not in STOP for i in ids[:-1]))
    else:
        require(r['terminated'] is True and job.output == r['answer']+r['think_including_close']+1)


def validate_batch(jobs, batch, prefix):
    require(batch['console_qualified'] is False and batch['slots'] == 2618
            and batch['prefix'] == prefix and batch['state_bytes'] == 66175712)
    total = batch['prefix_expert_bytes']
    require(records(total) and (total > 0) == (prefix > 0))
    for job,q in zip(jobs,batch['queries'],strict=True):
        r = job.run
        require(q['positions'] == r['prompt'] > prefix and q['scores_sha256'] == r['scores_sha256'])
        if 'ids' in r:
            require(q['ids'] == r['ids'])
        else:
            require(q['case'] == job.name and q['output'] == job.output)
        if 'grade' in q:
            require(q.get('name',q.get('case')) == job.name and q['grade'] == job.grade
                    and q['prompt_sha256'] == r['prompt_sha256'])
        require(records(q['prompt_bytes']) and records(q['decode_bytes']))
        total += q['prompt_bytes'] + q['decode_bytes']
    require(total == batch['expert_bytes'])


class Archive:
    """Optionally reconstruct every selected prompt from the two pinned source assets."""
    def __init__(self, source=None):
        self.hashes = {}
        self.jobs = {}
        self.warm = {}
        self.zero = {}
        self.inputs = {}
        if source is not None:
            self.render, self.tok = facts.render(source)
            self.tool, _ = tools.prompts(source)
            self.dsh, _ = effort.render(source)
        self.migration()
        self.directory()
        self.inventory(False)
        self.inventory(True)
        self.efforts()

    def read(self, rel):
        raw = (ROOT/rel).read_bytes()
        self.hashes[rel] = sha256(raw).hexdigest()
        if rel.endswith('.jsonl'):
            return list(map(json.loads,raw.splitlines()))
        return json.loads(raw)

    def add(self, arm, jobs, encode):
        require(arm not in self.jobs and len(jobs) == len({j.name for j in jobs})
                == (6 if arm.startswith('transfer-') else 12))
        self.jobs[arm] = jobs
        for job in jobs:
            validate_job(job)
        if hasattr(self,'tok'):
            prompts = []
            for i,j in enumerate(jobs):
                ids = encode(i)
                require(len(ids) == j.run['prompt'] and procedure.fingerprint(ids) == j.run['prompt_sha256'])
                prompts.append(ids)
                if 'ids' in j.run:
                    text = self.tok.decode(j.run['ids'][:-1],skip_special_tokens=False)
                    require(text.strip() == j.text.strip())
            self.inputs[arm] = prompts

    def batch(self, arm, result, prefix):
        validate_batch(self.jobs[arm], result, prefix)
        if self.inputs and prefix:
            first = self.inputs[arm][0][:prefix]
            require(all(p[:prefix] == first for p in self.inputs[arm]))
        (self.warm if prefix else self.zero)[arm] = result

    def migration(self):
        plan = self.read('procedure/design.json')
        require(plan['cases'] == list(map(asdict,procedure.CASES)) and plan['revision'] == REVISION
                and plan['binary'] == procedure.BINARY and plan['console_qualified'] is False
                and plan['tokenizer'] == TOK and plan['template'] == TEMPLATE)
        rows = self.read('procedure/calls.jsonl')
        procedure.summary(rows)
        for row,spec in zip(rows,plan['runs'],strict=True):
            require(all(row[k]==spec[k] for k in ('arm','name')) and
                    (row['run']['prompt_sha256'],row['run']['prompt']) == (spec['sha256'],spec['tokens']))
        for arm in ('bare','compact',*procedure.ARMS):
            if arm in procedure.ARMS:
                selected = [r for r in rows if r['arm']==arm]
                render = procedure.prompt
            else:
                h,*selected = self.read('procedure/'+arm+'.jsonl')
                require(h['binary']==procedure.BINARY and h['console_qualified'] is False)
                render = bare.prompt
            jobs = []
            for c,r in zip(procedure.CASES,selected,strict=True):
                require(r['name']==c.name and r['arm']==arm
                        and procedure.grade(c,r['text'],True)==r['grade']
                        and procedure.deterministic(c)==c.expected)
                jobs.append(Job(c.name,r['run'],r['grade'],text=r['text']))
            self.add('api-'+arm,jobs,lambda i:self.render(render(procedure.CASES[i],arm)))
        for mode in ('warm','zero'):
            report = self.read('procedure/'+mode+'.json')
            require(report['binary']==BRANCH and report['continuous'] and report['console_qualified'] is False
                    and report['cold_sha256']==self.hashes['procedure/calls.jsonl']
                    and report['plan_sha256']==self.hashes['procedure/design.json'])
            for arm,prefix in [('brief',64),('procedure',128)]:
                self.batch('api-'+arm,report[arm],prefix if mode=='warm' else 0)

    def directory(self):
        header,*rows = self.read('memory/facts.jsonl')
        cases = list(facts.cases())
        require(header['binary']==procedure.BINARY and header['console_qualified'] is False
                and header['plan']==fingerprint(cases))
        jobs, prompts = [], []
        for c,r in zip(cases,rows,strict=True):
            require(r['case']==c)
            if c['mode']=='all_current':
                ok = r['answer']==facts.active(c['i'],2)
                require(r['passed'] is ok)
                jobs.append(Job(str(c['i']),r['run'],'pass' if ok else 'answer',text=r['answer']))
                prompts.append(c['content'])
        self.add('directory',jobs,lambda i:self.render(prompts[i]))
        batch = self.read('memory/scored.json')
        require(batch['binary']==BRANCH and batch['continuous'] and batch['console_qualified'] is False)
        for prefix in (192,0):
            self.batch('directory',batch[f'directory_{prefix}'],prefix)

    def inventory(self, transfer):
        cases = compact.PROBES if transfer else tools.CASES
        design = list(map(asdict,cases)) if transfer else tools.self_check()
        files = ('transfer','transfer-rule','transfer-schema') if transfer else ('compact-calls','clarified','tools')
        for arm,file in zip(INVENTORY,files,strict=True):
            label = ('transfer-' if transfer else 'inventory-')+arm
            path = 'tool-eval/'+file+'.jsonl'
            header,*rows = self.read(path)
            require(header['plan_sha256']==fingerprint(design) and header['binary']==tools.BINARY
                    and header['console_qualified'] is False)
            if arm=='schema':
                contract = dict(rule=tools.RULE,tools=tools.TOOLS)
                score = tools.score
            else:
                contract = compact.CONTRACT if arm=='compact' else compact.CLARIFIED
                score = compact.grade
            if file!='tools':
                require(header['contract']==contract)
            jobs = []
            for c,r in zip(cases,rows,strict=True):
                require(c.key==r['key'] and score(c,r['text'])==r['grade'])
                jobs.append(Job(c.key,r['run'],r['grade'],not c.name,r['text']))
            self.add(label,jobs,lambda i:self.tool(cases[i]) if arm=='schema' else
                     self.render(contract+cases[i].question))
            if not transfer:
                batch = self.read('tool-eval/warm-'+file.removesuffix('-calls')+'.json')
                require(batch['arm']==file and batch['binary']==BRANCH and batch['console_qualified'] is False
                        and batch['cold_sha256']==self.hashes[path])
                self.batch(label,batch['warm'],320 if arm=='schema' else 64)

    def efforts(self):
        h,*rows = self.read('effort/stock.jsonl')
        spec = dict(cases=list(map(asdict,effort.CASES)),tools=effort.TOOLS,rule=effort.RULE)
        require(h['binary']==effort.BINARY['stock'] and h['variant']=='stock' and h['seed'] is None
                and h['console_qualified'] is False and h['steps']==512 and h['plan_sha256']==fingerprint(spec)
                and h['tokenizer']==TOK and h['template']==TEMPLATE)
        for mode in ('off','low'):
            selected = [r for r in rows if r['effort']==mode]
            jobs = []
            for c,r in zip(effort.CASES,selected,strict=True):
                require(c.key==r['case'] and r['grade'] in ('pass','fields','missed','value','tool','number'))
                jobs.append(Job(c.key,r,r['grade'],not c.tool))
            arm = 'dsh-'+mode
            self.add(arm,jobs,lambda i:self.dsh(effort.CASES[i],mode))
            for reuse in ('full','zero'):
                batch = self.read(f'effort/reuse-{mode}-{reuse}.json')
                require(batch['binary']==BRANCH and batch['effort']==mode and batch['mode']==reuse
                        and batch['cold_sha256']==self.hashes['effort/stock.jsonl'] and batch['steps']==64)
                self.batch(arm,batch,374 if reuse=='full' else 0)
