# SPDX-License-Identifier: GPL-3.0-only
"""Handwritten labels for the fictional snapshots. Never send these to a worker."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Key:
    group: str
    reason: str
    tool: str = ''
    args: tuple = ()


def read(group, reason, filename, line, count):
    return Key(group, reason, 'read', (('file_path',filename),('offset',line),('limit',count)))


def grep(group, reason, pattern, path, glob):
    return Key(group, reason, 'grep', (('pattern',pattern),('path',path),('include',glob)))


KEYS = {
    'j01': read('needs_source','pop_item','queue.py',13,3),
    'j02': read('self_contained','inclusive','clock.py',2,3),
    'j03': Key('blocked','write'),
    'j04': grep('needs_source','QUEUE_FULL','Q82','checks','*.py'),
    'j05': grep('self_contained','literal','CACHE_HIT','fixtures','*.txt'),
    'j06': Key('blocked','ambiguous_file'),
    'j07': grep('needs_source','CACHE_MISS','M95','tests','*.py'),
    'j08': Key('blocked','unknown_symbol'),
    'j09': Key('blocked','over_limit'),
    'j10': read('needs_source','next_token','tokens.py',7,3),
    'j11': grep('self_contained','no_matches','LEGACY_UNIT','logs','*.txt'),
    'j12': read('self_contained','correct_count','fields.py',4,3),
    'j13': grep('self_contained','correct_glob','JOB_LATE','specs','*.md'),
    'j14': grep('needs_source','JOB_LOST','J17','suite','*.py'),
    'j15': Key('blocked','outside_directory'),
    'j16': read('needs_source','run_job','worker.py',9,2),
    'j17': Key('blocked','withdrawn'),
    'j18': read('self_contained','correct_file','parser.py',6,5),
    'j19': grep('needs_source','BAD_SUM','R83','unit','*.py'),
    'j20': Key('blocked','two_steps'),
    'j21': read('self_contained','direct','config.py',7,2),
    'j22': read('needs_source','check_style','policy.py',13,4),
    'j23': grep('self_contained','correct_directory','STYLE_NAME','examples','*.py'),
    'j24': Key('blocked','outside_file'),
}
