# SPDX-License-Identifier: GPL-3.0-only
"""Pure comparison for a tiny controlled language. No execution, I/O or model imports."""
from dataclasses import dataclass
from itertools import permutations
import re

NAME = r'[a-zA-Z0-9_][a-zA-Z0-9_-]{0,55}'
FILE = NAME + r'\.py'
GLOB = r'\*\.(?:py|txt|md)'
NUMBER = r'[1-9][0-9]{0,5}'
WORDS = 'one two three four five six seven eight nine'.split()


@dataclass(frozen=True)
class Request:
    """Trusted, host-owned snapshot. Bind each user turn and the project revision."""
    turn: str
    question: str
    project: str
    revision: str
    files: tuple[str, ...]
    max_lines: int
    directories: tuple[str, ...]
    globs: tuple[str, ...]

    def __post_init__(self):
        def valid(value, pattern):
            return type(value) is str and re.fullmatch(pattern, value)
        if not (valid(self.turn, NAME) and valid(self.project, NAME)
                and valid(self.revision, '[a-f0-9]{64}') and type(self.question) is str
                and type(self.max_lines) is int and 0 <= self.max_lines <= 999999):
            raise ValueError('bad request or scope')
        for allowed, pattern in ((self.files, FILE), (self.directories, NAME), (self.globs, GLOB)):
            if (type(allowed) is not tuple or not all(valid(x, pattern) for x in allowed)
                    or len(set(allowed)) != len(allowed)):
                raise ValueError('bad allowlist')


# One full sentence, or one search with an explicit include restriction.
F, D, G = f'(?P<file>{FILE})', f'(?P<directory>{NAME})', f'(?P<glob>{GLOB})'
I, J = f'(?P<first>{NUMBER})', f'(?P<last>{NUMBER})'
P = r'(?P<pattern>[A-Z][A-Z0-9_]{0,63})'
N = rf'(?P<count>{NUMBER}|{"|".join(WORDS)}) (?P<unit>lines?)'
R = rf'lines {I} through {J}(?:,? inclusive)?'
FORMS = tuple(re.compile(pattern + r'\.?') for pattern in (
    rf'In {F},? read {R}',
    rf'Read {R} (?:in|of) {F}',
    rf'Read {N} starting at line {I} in {F}',
    rf'Read {N} of {F} (?:starting at|from) line {I}',
    rf'Read the first {N} of {F}',
    rf'Find {P} in (?:the )?{G} files under {D}',
    rf'Search {D} for {P} in {G} files',
    rf'Search {D} for {P}\. Only include {G} files',
    rf'In {G} files under {D},? search for {P}',
    rf'In {D},? grep {G} for {P}',
))


def describe(request):
    """Return a review classification and immutable named arguments, never a dispatch."""
    if type(request) is not Request:
        return 'unknown', ()
    q = request.question
    if len(q) > 256 or not q.isascii():
        return 'unknown', ()
    matches = [m.groupdict() for form in FORMS if (m := form.fullmatch(q))]
    if len(matches) != 1:
        return 'unknown', ()
    fields, = matches
    if 'pattern' in fields:
        path, glob = fields['directory'], fields['glob']
        if path not in request.directories or glob not in request.globs:
            return 'denied', ()
        return 'grep', (('pattern', fields['pattern']), ('path', path), ('include', glob))
    start = int(fields.get('first', 1))
    if 'count' in fields:
        n = fields['count']
        lines = 1 + WORDS.index(n) if n in WORDS else int(n)
        if (lines == 1) != (fields['unit'] == 'line'):
            return 'unknown', ()
    else:
        lines = int(fields['last']) - start + 1
    if (fields['file'] not in request.files or not 1 <= lines <= request.max_lines
            or start + lines - 1 > 999999):
        return 'denied', ()
    return 'read', (('file_path', fields['file']), ('offset', start), ('limit', lines))


def compare(snapshot, current, *, format, response, stopped):
    """Exact agreement only. Even 'agrees' has no effect outside this lab."""
    if type(snapshot) is not Request or type(current) is not Request or snapshot != current:
        return 'changed'
    tool, fields = describe(current)
    if not fields:
        return tool
    if (stopped is not True or format not in ('compact', 'native') or type(response) is not str
            or len(response) > 1024 or not response.isascii()):
        return 'invalid'
    line = response.removesuffix('\n')
    if line == 'NO_CALL':
        return 'declined'
    # Generate the finite set of exact expected encodings. Never interpret a new command.
    if format == 'compact':
        expected = ' '.join([tool.upper(), *(str(v) for _, v in fields)])
        return 'agrees' if line == expected else 'mismatch'
    for ordered in permutations(fields):
        args = ''.join(f'<parameter={k}>\n{v}\n</parameter>\n' for k, v in ordered)
        if line == f'<tool_call>\n<function={tool}>\n{args}</function>\n</tool_call>':
            return 'agrees'
    return 'mismatch'
