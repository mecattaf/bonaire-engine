# SPDX-License-Identifier: GPL-3.0-only
"""Expert-authored virtual projects. No historical or generated responses."""
from dataclasses import dataclass

from references.loyal_memory import procedure
from .checker import Edit, Grant, SIGNATURES, Snapshot, revision


@dataclass(frozen=True)
class Exercise:
    tree: Snapshot
    symbols: tuple
    writable: tuple
    key: tuple  # Handwritten target lines. Never sent to a proposer.

    def grant(self, form):
        return Grant(self.tree.root,revision(self.tree),self.symbols,self.writable,form)


DEVELOPMENT = tuple(
    Exercise(Snapshot(c.name,(('main.py',f'from api import {c.name}\n'+c.call(c.args)+'\n'),)),
             (c.name,),('main.py',),
             () if c.old==c.new else (Edit('main.py',2,c.expected),))
    for c in procedure.CASES
)

# Multi-file, alias and shadow-name extension. No example is a copy of the
# development fixture. Keep related calls together as one scored project.
CHALLENGE = (
    Exercise(Snapshot('parcel',(
        ('cli/main.py', 'from api import move as deliver\ndeliver(inbox, final)\ndeliver(a.src, b.dst)\n'),
        ('jobs/main.py', 'from api import move\n# move(target, source) appears in the manual\nmove(pool, desk)\n'),
        ('tests/main.py', 'from stable import move\nmove(inbox, final)\n'),
    )),('move',),('cli/main.py','jobs/main.py'),(
        Edit('cli/main.py',2,'deliver(final, inbox)'),
        Edit('cli/main.py',3,'deliver(b.dst, a.src)'),
        Edit('jobs/main.py',3,'move(desk, pool)'))),
    Exercise(Snapshot('palette',(
        ('canvas.py', 'from api import draw\nfrom api import label as caption\n'
                      'draw(cursor.y, cursor.x, size)\ncaption(pair.value, pair.key)\n'),
        ('tags.py', 'from stable import label as caption\ncaption(pair.value, pair.key)\n'),
    )),('draw','label'),('canvas.py','tags.py'),(
        Edit('canvas.py',3,'draw(size, cursor.x, cursor.y)'),
        Edit('canvas.py',4,'caption(pair.key, pair.value)'))),
    Exercise(Snapshot('socket',(
        ('network.py','from api import connect as attach\nattach(target.ip, target.port)\n'),
        ('server.py','from api import bind\nbind(host, protocol, transport, options)\n'),
    )),('connect','bind'),('network.py','server.py'),()),
    Exercise(Snapshot('queues',(
        ('worker.py', 'from api import route as schedule\nfrom api import post\n'
                      'schedule(lane, rank, team, job)\npost(payload, event, retry)\n'),
    )),('post','route'),('worker.py',),(
        Edit('worker.py',3,'schedule(rank, job, lane, team)'),
        Edit('worker.py',4,'post(retry, payload, event)'))),
    Exercise(Snapshot('frames',(
        ('src/codec.py','from api import write as save\nsave(file, header.size, data.offset)\n'),
        ('tests/codec.py','from api import fetch as load\nload(buffer, first, total, stride)\n'),
    )),('write','fetch'),('src/codec.py','tests/codec.py'),(
        Edit('src/codec.py',2,'save(file, data.offset, header.size)'),
        Edit('tests/codec.py',2,'load(total, buffer, stride, first)'))),
    Exercise(Snapshot('archive',(
        ('tasks.py','from stable import copy\nfrom api import copy as clone\n'
                    'from api import move\ncopy(src, dst)\nclone(a.out, b.input)\nmove(old, new)\n'),
    )),('copy',),('tasks.py',),(Edit('tasks.py',5,'clone(b.input, a.out)'),)),
    Exercise(Snapshot('rows',(
        ('table.py','from api import put\nfrom api import crop as trim\n'
                    'put(row.key, row.data, row.key)\ntrim(h, w, top, left)\n'),
    )),('put','crop'),('table.py',),(
        Edit('table.py',3,'put(row.data, row.key, row.key)'),
        Edit('table.py',4,'trim(left, top, w, h)'))),
    Exercise(Snapshot('echo',(
        ('alias.py','from api import move as mirror\nmirror(here, here)\n'),
        ('mirror.py','from stable import move as mirror\nmirror(a, b)\n'),
    )),('move',),('alias.py',),()),
)


def public(exercise,form):
    """Emit the complete visible problem and access rules, excluding the key."""
    grant = exercise.grant(form)
    syntax = {
        'lines':'Use ROOT/PATH:LINE CALL on one line per edit. Lines are 1-based. Sort by path then line.',
        'unified':'Return Python difflib.unified_diff, two context lines, paths a/ROOT/PATH and b/ROOT/PATH, '
                  'no dates, sorted by path.',
    }[form]
    signatures = [f'{symbol}({", ".join(SIGNATURES[symbol][0])}) -> '
                  f'{symbol}({", ".join(SIGNATURES[symbol][1])})' for symbol in grant.symbols]
    return '\n'.join([
        'Migrate every call bound to these api symbols. Preserve each parameter binding. '
        'All argument reads are stable and side-effect-free. Keep positional calls and local aliases. '
        'Leave stable imports, other symbols, unchanged calls and comments untouched. '
        'Use a comma and one space between arguments of changed calls.',
        syntax+' Use LF including a final LF. No fences or prose. Reply NO_CHANGE on its own line for no edits.',
        'Root '+grant.root, 'Writable '+', '.join(grant.writable),
        *signatures,
        *(f'File {path}\n{body}' for path,body in sorted(exercise.tree.files)),
    ])
