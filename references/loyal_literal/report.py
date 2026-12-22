# SPDX-License-Identifier: GPL-3.0-only
"""Retrospective coverage on the frozen synthetic panels. No model or action."""
import argparse
from collections import Counter
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path

from . import rules


def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def snapshot(turn, question, name, project):
    return rules.Request(turn, question, name, digest(asdict(project)),
                         (project.module, project.other), project.max_lines,
                         project.directories, ('*.py', '*.txt', '*.md'))


def report(cases, projects, keys):
    # The synthetic digest tags project state. The rules never see source or labels.
    decisions = [rules.describe(snapshot(job.key, job.question, job.project,
                                         projects[job.project])) for job in cases]
    if len(cases) != len(keys) or {job.key for job in cases} != keys.keys():
        raise ValueError('incomplete panel')
    groups = {}
    incorrect = []
    for job, (status, args) in zip(cases, decisions, strict=True):
        groups.setdefault(status, []).append(job.key)
        key = keys[job.key]
        if status != 'unknown':
            tool = status if args else ''
            if tool != key.tool or dict(args) != dict(key.args):
                incorrect.append(job.key)
    unknown = Counter(keys[k].group for k in groups.get('unknown', []))
    return dict(rules_sha256=sha256(Path(rules.__file__).read_bytes()).hexdigest(),
                cases_sha256=digest([asdict(q) for q in cases]),
                keys_sha256=digest([asdict(keys[q.key]) for q in cases]),
                projects_sha256=digest({k: asdict(p) for k, p in projects.items()}),
                decisions=groups, wrong_known=incorrect, unresolved=unknown)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('panel', choices=('dev', 'fresh'))
    tag = parser.parse_args().panel
    if tag == 'dev':
        from references.loyal_calibration.fixtures import CASES, PROJECTS
        from references.loyal_calibration.keys import KEYS
    else:
        from references.loyal_calibration.fresh import CASES, PROJECTS, KEYS
    print(json.dumps(report(CASES, PROJECTS, KEYS), indent=2, sort_keys=True))
