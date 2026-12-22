# SPDX-License-Identifier: GPL-3.0-only
"""Closed-world API permutations over trusted in-memory snapshots. Never apply a patch."""
from dataclasses import dataclass
from difflib import unified_diff
from hashlib import sha256
import json
import keyword
import re

from references.loyal_memory import procedure as api


# Only the trusted signature changes from the original exercise enter the checker.
SIGNATURES = {c.name:(tuple(c.old.split()),tuple(c.new.split())) for c in api.CASES}
FORMS = ('unified','lines')
MAX_REPLY = 8192
MODULE = re.compile(r'from (api|stable) import ([a-z][a-z0-9_]{0,30})(?: as ([a-z][a-z0-9_]{0,30}))?')
PATH = re.compile(r'(?:[a-z][a-z0-9_]{0,30}/){0,2}[a-z][a-z0-9_]{0,30}\.py')


@dataclass(frozen=True)
class Snapshot:
    root: str
    files: tuple  # (relative path, ASCII source), in trusted scope


@dataclass(frozen=True)
class Grant:
    root: str
    revision: str
    symbols: tuple
    writable: tuple
    form: str


@dataclass(frozen=True,order=True)
class Edit:
    path: str
    line: int
    replacement: str


def require(condition):
    if not condition:
        raise ValueError('unsupported project or access scope')


def revision(snapshot):
    """Fingerprint trusted source, root identity and the precise signature contracts."""
    raw = json.dumps([snapshot.root,sorted(snapshot.files),SIGNATURES],sort_keys=True).encode()
    return sha256(raw).hexdigest()


def supported(roots, grant):
    require(type(roots) is tuple and 1 <= len(roots) <= 8 and type(grant) is Grant)
    require(grant.form in FORMS and type(grant.root) is str and re.fullmatch(api.NAME,grant.root))
    selected = [s for s in roots if type(s) is Snapshot and s.root==grant.root]
    require(len(selected)==1)
    project = selected[0]
    require(type(project.files) is tuple and 1 <= len(project.files) <= 8)
    paths = set()
    for path,body in project.files:
        require(PATH.fullmatch(path) and path not in paths)
        paths.add(path)
        require(0 < len(body) <= 4096 and body.endswith('\n') and body.count('\n')<=64)
        require(all(len(s)<=160 and s.isascii() and s.isprintable() for s in body.split('\n')))
    for settings,allowed in ((grant.symbols,SIGNATURES),(grant.writable,paths)):
        require(type(settings) is tuple and 0 < len(settings) <= len(allowed)
                and len(set(settings))==len(settings) and all(x in allowed for x in settings))
    require(revision(project)==grant.revision)
    return project


def reference(roots, grant):
    """Find every bound call, including calls outside the writable file set."""
    project = supported(roots,grant)
    edits = []
    observed = set()
    for path,body in sorted(project.files):
        imports = {}
        for n,line in enumerate(body.splitlines(),1):
            if not line or line.startswith('#'):
                continue
            if declaration:=MODULE.fullmatch(line):
                module, symbol, alias = declaration.groups()
                local = alias or symbol
                require(symbol in SIGNATURES and not keyword.iskeyword(local) and local not in imports)
                imports[local] = module,symbol
                continue
            call = api.CALL.fullmatch(line)
            require(call and call[1] in imports)
            local = call[1]
            module,symbol = imports[local]
            old,new = SIGNATURES[symbol]
            args = [v.strip() for v in call[2].split(',')]
            require(len(args)==len(old) and all(not keyword.iskeyword(part) for v in args for part in v.split('.')))
            if module!='api' or symbol not in grant.symbols:
                continue
            observed.add(symbol)
            # Derive the new actuals directly from the old parameter indices.
            wanted = [args[old.index(k)] for k in new]
            if wanted!=args:
                require(path in grant.writable)
                edits.append(Edit(path,n,local+'('+', '.join(wanted)+')'))
    require(observed==set(grant.symbols))
    return project, tuple(edits)


def serialize(project, edits, form):
    """Build the one allowed byte string for a fixed style. Arguments are trusted."""
    require(form in FORMS)
    if not edits:
        return b'NO_CHANGE\n'
    if form=='lines':
        output = ''.join(f'{project.root}/{e.path}:{e.line} {e.replacement}\n' for e in sorted(edits))
    else:
        sections = []
        for path,body in sorted(project.files):
            before = body.splitlines(keepends=True)
            after = before.copy()
            for e in edits:
                if e.path==path:
                    after[e.line-1] = e.replacement+'\n'
            name = project.root+'/'+path
            sections.extend(unified_diff(before,after,'a/'+name,'b/'+name,n=2))
        output = ''.join(sections)
    require(0 < len(output) <= MAX_REPLY)
    return output.encode('ascii')


def matches(reference_bytes, proposal, complete):
    """The untrusted payload never reaches a parser, interpreter or path operation."""
    return (complete is True and type(proposal) is bytes and 0 < len(proposal) <= MAX_REPLY
            and proposal==reference_bytes)


def verify(roots, issued, current, proposal, *, complete):
    """Both grants, current roots and completion status must come from the trusted host."""
    if type(issued) is not Grant or issued!=current:
        return False
    try:
        project,edits = reference(roots,current)
        return matches(serialize(project,edits,current.form),proposal,complete)
    except (ValueError,TypeError):
        return False
