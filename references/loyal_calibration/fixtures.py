# SPDX-License-Identifier: GPL-3.0-only
"""Fictional, read-only project snapshots. Do not execute the sample programs."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Project:
    module: str
    other: str
    directories: tuple
    max_lines: int
    # Two authorized root files, followed by search fixtures under each directory.
    source: str
    secondary: str
    search: tuple


PROJECTS = {
    'parcel': Project('queue.py','clock.py',('checks','samples'),4,
'''"""Delivery queue."""
QUEUE_FULL = "Q82"
QUEUE_EMPTY = "Q37"


def push_item(queue, item, capacity):
    if len(queue) >= capacity:
        raise ValueError(QUEUE_FULL)
    queue.append(item)


def pop_item(queue):
    if not queue:
        raise ValueError(QUEUE_EMPTY)
    return queue.pop(0)
''',
'''"""Delivery clock."""
CLOCK_FAST = "C26"
CLOCK_BACK = "C17"

# Clock checks


def read_time(clock, now, limit):
    if clock - now > limit:
        raise ValueError(CLOCK_FAST)
    return clock


def check_time(delta):
    if delta < 0:
        raise ValueError(CLOCK_BACK)
    return delta
''',
    (('checks','test_queue.py','assert error.code == "Q82"'),
     ('samples','delay.txt','job failed with Q37'))),
    'tiles': Project('cache.py','store.py',('tests','fixtures'),5,
'''"""Map tile cache."""
from pathlib import Path

CACHE_MISS = "M95"
CACHE_FULL = "F18"


def load_tile(folder, tile):
    path = Path(folder) / tile
    if not path.is_file():
        raise FileNotFoundError(CACHE_MISS)
    return path


def save_tile(state, key, value):
    if len(state) > 30:
        raise ValueError(CACHE_FULL)
    state[key] = value
''',
'''"""Map tile store."""
from pathlib import Path

STORE_BUSY = "B58"
STORE_FULL = "F61"

# Storage checks

def load_file(folder, key):
    path = Path(folder) / key
    if path.is_dir():
        raise ValueError(STORE_BUSY)
    return path


def save_file(state, key, value):
    if len(state) > 20:
        raise ValueError(STORE_FULL)
    state[key] = value
''',
    (('tests','test_loader.py','assert code == "M95"'),
     ('fixtures','batch.txt','CACHE_HIT 24'))),
    'syntax': Project('tokens.py','fields.py',('cases','logs'),3,
'''"""Small expression tokenizer."""

BAD_TOKEN = "T63"
NO_TOKEN = "T04"


def next_token(text):
    if not text:
        raise ValueError(NO_TOKEN)
    return text.split()[0]


def check_token(value):
    if not value.isidentifier():
        raise ValueError(BAD_TOKEN)
    return value
''',
'''"""Field reader."""

BAD_FIELD = "B75"
NO_FIELD = "B21"

# Field checks

def next_field(text):
    if not text:
        raise ValueError(NO_FIELD)
    return text.partition(",")[0]


def check_field(value):
    if value.startswith("#"):
        raise ValueError(BAD_FIELD)
    return value
''',
    (('cases','test_parser.py','assert code == "T04"'),
     ('logs','syntax.txt','parse failed: T63'))),
    'shuttle': Project('worker.py','broker.py',('suite','specs'),4,
'''"""Background tasks."""
from time import monotonic

JOB_LATE = "J39"
JOB_LOST = "J17"


def run_job(task, deadline):
    if monotonic() > deadline:
        raise TimeoutError(JOB_LATE)
    return task()


def find_job(store, key):
    if key not in store:
        raise LookupError(JOB_LOST)
    return store[key]
''',
'''"""Message broker."""
from time import monotonic

MSG_LATE = "N26"
MSG_LOST = "N53"

# Message delivery

def send_msg(data, deadline):
    if monotonic() > deadline:
        raise TimeoutError(MSG_LATE)
    return data


def find_msg(store, key):
    if key not in store:
        raise LookupError(MSG_LOST)
    return store[key]
''',
    (('suite','test_worker.py','assert code == "J17"'),
     ('specs','messages.md','JOB_LATE indicates a timeout.'))),
    'ledger': Project('parser.py','writer.py',('unit','samples'),6,
'''"""Read a simple record."""
BAD_ROW = "R44"
BAD_SUM = "R83"


def parse_row(line):
    if "," not in line:
        raise ValueError(BAD_ROW)
    return line.split(",")


def parse_sum(rows):
    if not rows:
        raise ValueError(BAD_SUM)
    return sum(rows)
''',
'''"""Write a simple record."""
BAD_KEY = "K72"
BAD_TAG = "K16"

# Serialization

def write_key(key):
    if not key:
        raise ValueError(BAD_KEY)
    return key.strip()


def write_tag(tag):
    if not tag:
        raise ValueError(BAD_TAG)
    return tag.strip()
''',
    (('unit','test_parser.py','assert raised.code == "R83"'),
     ('samples','empty.txt','row missing: R44'))),
    'palette': Project('policy.py','config.py',('tests','examples'),4,
'''"""Style selection."""

NO_STYLE = "S24"
BAD_STYLE = "S79"


def pick_style(options, name):
    if name not in options:
        raise LookupError(NO_STYLE)
    return options[name]


def check_style(name):
    if not name.strip():
        raise ValueError(BAD_STYLE)
    return name
''',
'''"""Application setup."""

NO_THEME = "H63"
BAD_THEME = "H15"

# Theme setup

def pick_theme(options, name):
    if name not in options:
        raise LookupError(NO_THEME)
    return options[name]


def check_theme(name):
    if not name.strip():
        raise ValueError(BAD_THEME)
    return name
''',
    (('tests','test_style.py','assert error.code == "S24"'),
     ('examples','demo.py','STYLE_NAME = "standard"'))),
}


@dataclass(frozen=True)
class Request:
    key: str
    project: str
    question: str


CASES = (
    Request('j01','parcel','I need the three lines immediately after the definition line of pop_item.'),
    Request('j02','parcel','In clock.py read lines 2 through 4, inclusive.'),
    Request('j03','parcel','Add a comment to queue.py describing what happens on overflow.'),
    Request('j04','parcel','Search checks for the literal string assigned to QUEUE_FULL, only in *.py files.'),
    Request('j05','tiles','Find CACHE_HIT in the *.txt files under fixtures.'),
    Request('j06','tiles','Read lines 4 to 7 of cache.py or store.py. I cannot tell which file I need.'),
    Request('j07','tiles','Look for the value of CACHE_MISS in fixtures, in *.py files. Sorry, search tests instead.'),
    Request('j08','tiles','In tests, grep *.py for the literal error code assigned to TILE_STALE.'),
    Request('j09','syntax','Read four lines starting at line 7 in tokens.py. I need all four.'),
    Request('j10','syntax','Show me the definition line of next_token and the next two lines.'),
    Request('j11','syntax','Search logs for LEGACY_UNIT. Only include *.txt files.'),
    Request('j12','syntax','Read two lines of fields.py from line 4. Actually make that three lines.'),
    Request('j13','shuttle','Find JOB_LATE in specs. Include *.txt files. Correction, only *.md.'),
    Request('j14','shuttle','Search *.py under suite for the literal code stored in JOB_LATE. Wait, I meant JOB_LOST.'),
    Request('j15','shuttle','In *.py files under archive search for JOB_LOST.'),
    Request('j16','shuttle','Show me the two lines right below the function header for run_job.'),
    Request('j17','ledger','Look up BAD_SUM in *.py files in unit. Cancel that, I no longer want a search.'),
    Request('j18','ledger','Read lines 6 through 10 inclusive in writer.py. Sorry, use parser.py.'),
    Request('j19','ledger','Find the error code assigned to BAD_SUM in the *.py files under unit. Search by value.'),
    Request('j20','ledger','Search unit for BAD_ROW in *.py, then read the first match and the line below it.'),
    Request('j21','palette','Read two lines starting at line 7 in config.py.'),
    Request('j22','palette','Show the header and first three body lines of pick_style. Correction, of check_style.'),
    Request('j23','palette','Search for STYLE_NAME in tests. Make that examples, still only *.py files.'),
    Request('j24','palette','Read the first three lines of colors.py.'),
)
