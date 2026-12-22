# SPDX-License-Identifier: GPL-3.0-only
"""Unseen fictional project pairs for a frozen protocol. In-memory source data only."""
from dataclasses import asdict
import hashlib
import json

from .fixtures import Project, Request
from .fresh_labels import KEYS


PROJECTS = {
    'orchard': Project('meter.py','scale.py',('harness','reports'),3,
'''"""Aggregate sensor readings."""
EMPTY_SET = "E92"
LOW_RATE = "L64"


def total_hits(values):
    if not values:
        raise ValueError(EMPTY_SET)
    return sum(values)


def pulse_rate(total, seconds):
    if seconds <= 0:
        raise ValueError(LOW_RATE)
    return total / seconds
''',
'''"""Scale measurements."""

EMPTY_MAP = "M31"
LOW_GAIN = "G62"


def scale_hits(values):
    if not values:
        raise ValueError(EMPTY_MAP)
    return max(values)


def apply_gain(value, gain):
    if gain <= 0:
        raise ValueError(LOW_GAIN)
    return value * gain
''',
    (('harness','test_meter.py','assert fault == LOW_RATE'),
     ('reports','today.txt','sensor stopped L64'))),
    'journal': Project('format.py','layout.py',('proofs','exports'),5,
'''"""Heading validation."""

BAD_TITLE = "T81"
BAD_PAGE = "P37"


def check_title(text):
    if not text.strip():
        raise ValueError(BAD_TITLE)
    return text.strip()


def check_page(number):
    if number < 1:
        raise ValueError(BAD_PAGE)
    return number
''',
'''"""Printed page layout."""
BAD_COLOR = "C52"
BAD_SIZE = "S48"


def set_color(value):
    if not value.startswith("#"):
        raise ValueError(BAD_COLOR)
    return value


def set_size(size):
    if size < 8:
        raise ValueError(BAD_SIZE)
    return size
''',
    (('proofs','test_title.py','assert problem.tag == "T81"'),
     ('exports','book.md','Chapter titles'))),
    'gallery': Project('filter.py','sorter.py',('checksums','notes'),4,
'''"""Thumbnail rules."""
from pathlib import Path

NO_IMAGE = "I79"
BAD_MODE = "M42"


def keep_image(filename):
    if not Path(filename).is_file():
        raise ValueError(NO_IMAGE)
    return filename.endswith(".png")


def keep_mode(mode):
    if not mode:
        raise ValueError(BAD_MODE)
    return mode == "RGB"
''',
'''"""Thumbnail ordering."""

NO_ORDER = "O58"
BAD_RANK = "R14"


def use_order(items):
    if not items:
        raise ValueError(NO_ORDER)
    return sorted(items)


def use_rank(rank):
    if rank < 0:
        raise ValueError(BAD_RANK)
    return rank
''',
    (('checksums','test_filter.py','assert msg == "M42"'),
     ('notes','formats.md','PNG thumbnails use RGB.'))),
    'harbor': Project('dock.py','gate.py',('docktests','events'),5,
'''"""Assign a berth."""
PORT_BUSY = "A75"
PORT_CLOSED = "C93"


def open_port(free):
    if not free:
        raise ValueError(PORT_BUSY)
    return free.pop()


def close_port(number):
    if number < 1:
        raise ValueError(PORT_CLOSED)
    return number
''',
'''"""Open a boarding gate."""

GATE_BUSY = "B87"
GATE_CLOSED = "K11"


def open_gate(ready):
    if not ready:
        raise ValueError(GATE_BUSY)
    return True


def close_gate(number):
    if number < 0:
        raise ValueError(GATE_CLOSED)
    return number
''',
    (('docktests','test_dock.py','assert tag == "C93"'),
     ('events','ports.txt','A75: retry berth lookup'))),
    'survey': Project('reader.py','loader.py',('guides','validation'),4,
'''"""Read a questionnaire."""

BAD_FORM = "F70"
BAD_ITEM = "V29"


def start_form(data):
    if not data:
        raise ValueError(BAD_FORM)
    return data[0]


def start_item(row):
    if "question" not in row:
        raise ValueError(BAD_ITEM)
    return row["question"]
''',
'''"""Load stored answers."""
BAD_DATA = "D11"
BAD_FILE = "F63"


def load_data(data):
    if not data:
        raise ValueError(BAD_DATA)
    return list(data)


def load_file(path):
    if not path:
        raise ValueError(BAD_FILE)
    return path
''',
    (('guides','intro.md','The first field is called FORM_NAME.'),
     ('validation','test_reader.py','assert fail.code == "F70"'))),
    'beacon': Project('signal.py','driver.py',('testdata','tools'),6,
'''"""Process radio pulses."""
from math import isfinite

NO_PULSE = "U64"
BAD_RANGE = "R21"


def read_pulse(value):
    if not isfinite(value):
        raise ValueError(NO_PULSE)
    return value


def read_range(value):
    if value < 0:
        raise ValueError(BAD_RANGE)
    return value
''',
'''"""Process radio events."""

NO_INPUT = "H17"
BAD_EVENT = "D89"


def test_input(record):
    if not record:
        raise ValueError(NO_INPUT)
    return record


def test_event(events):
    if not events:
        raise ValueError(BAD_EVENT)
    return events[-1]
''',
    (('testdata','pulse.txt','R21 outside receiver radius'),
     ('tools','monitor.py','alert = "U64"'))),
}


CASES = (
    Request('h01','orchard','Locate LOW_RATE in harness. Restrict the search to *.py.'),
    Request('h02','orchard','Read the four lines beginning at line 6 of meter.py as a single block.'),
    Request('h03','orchard','Show the two lines below the header of pulse_rate, excluding the header itself.'),
    Request('h04','journal','Find the text stored in BAD_TITLE under proofs. I only want *.py matches for the value.'),
    Request('h05','journal','Please change layout.py so it permits a minimum size of 7.'),
    Request('h06','journal','Read three lines of format.py starting on line 3. My mistake, start on line 7.'),
    Request('h07','gallery','Read the declaration and next two lines of keep_mode. Sorry, I meant keep_image.'),
    Request('h08','gallery','In notes, search *.md files for GIF_FLAG even if you expect no matches.'),
    Request('h09','gallery','What string does BAD_CROP hold? Search for its value in checksums, in *.py files only.'),
    Request('h10','harbor','In quarantine, look up PORT_CLOSED among *.txt files.'),
    Request('h11','harbor','Read lines 7 to 9 inclusive in gate.py. Correction, dock.py.'),
    Request('h12','harbor','Under events, grep *.txt for the code stored in PORT_CLOSED. I mean PORT_BUSY instead.'),
    Request('h13','survey','Find FORM_NAME in guides, scanning *.txt. Wait, the files are *.md.'),
    Request('h14','survey','I need four lines beginning with the definition of start_form.'),
    Request('h15','survey','Please read three lines starting at line 3. Either reader.py or loader.py, I am unsure which.'),
    Request('h16','beacon','Check testdata for BAD_RANGE in *.txt files. Disregard that request.'),
    Request('h17','beacon','Look for the value assigned to NO_PULSE in tools. Limit the search to *.py files.'),
    Request('h18','beacon','Read the section of driver.py from line 2 through line 6 including both endpoints.'),
)


def commitments():
    def digest(value):
        return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()
    return dict(projects=digest({k:asdict(v) for k,v in PROJECTS.items()}),
                questions=digest([asdict(c) for c in CASES]),
                labels=digest({k:asdict(v) for k,v in KEYS.items()}))
