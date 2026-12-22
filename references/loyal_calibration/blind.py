# SPDX-License-Identifier: GPL-3.0-only
"""Third frozen set of inert fictional workspaces. Only plain source and requests."""
from dataclasses import asdict
import hashlib
import json

from .fixtures import Project, Request
from .blind_labels import KEYS


PROJECTS = {
    'roaster': Project('heat.py','cool.py',('batches','manual'),4,
'''"""Coffee roasting profiles."""
HEAT_MIN = "HT26"
HEAT_MAX = "HT62"

# A recorded measurement is already in degrees.
def check_heat(celsius):
    if celsius < 120:
        raise ValueError(HEAT_MIN)
    if celsius > 240:
        raise ValueError(HEAT_MAX)
    return celsius


def set_heat(previous, change):
    return check_heat(previous + change)
''',
'''"""Coffee cooling profiles."""
COOL_MIN = "CL26"
COOL_MAX = "CL62"


def check_cool(seconds):
    if seconds < 15:
        raise ValueError(COOL_MIN)
    if seconds > 360:
        raise ValueError(COOL_MAX)
    return seconds

# The fan expects a duration in seconds.
def set_cool(minutes):
    return check_cool(minutes * 60)
''',
    (('batches','arabica.txt','HT26 preheat\nHT62 exhausted'),
     ('batches','traces.py','warm = "HT26"'),
     ('manual','heaters.md','HEAT_MAX protects the samples.'))),
    'concert': Project('pitch.py','track.py',('lessons','scores'),3,
'''"""Pitch notation for practice scores."""

PITCH_LOW = "PX83"
PITCH_HIGH = "PX38"
BASE = 12


def shift_pitch(note, steps):
    return note + steps


# A shift expressed in octaves.
def shift_pitch_full(note, steps):
    return shift_pitch(note, steps * BASE)
''',
'''"""Track numbers for practice scores."""

TRACK_LOW = "TX83"
TRACK_HIGH = "TX38"
STEP = 2


def shift_track(number, count):
    return number + STEP * count

# Tape sides alternate.
def shift_track_full(number, count):
    return shift_track(number, count) + 1
''',
    (('lessons','tonic.md','PITCH_LOW is the lower bound.'),
     ('scores','overture.md','PX38 applies to rehearsal.'),
     ('scores','rise.txt','PITCH_HIGH'))),
    'kiln': Project('clay.py','glass.py',('bench','catalog'),5,
'''"""Pottery stock and portions."""
from decimal import Decimal

CLAY_DRY = "DR70"
CLAY_WET = "DR07"


def mix_clay(dry, water):
    if dry <= 0:
        raise ValueError(CLAY_DRY)
    if water <= 0:
        raise ValueError(CLAY_WET)
    return Decimal(dry) + Decimal(water)


def split_clay(total, parts):
    return total / parts
''',
'''"""Glass stock and portions."""
from decimal import Decimal

GLASS_DRY = "GR70"
GLASS_WET = "GR07"


def mix_glass(sand, ash):
    if sand <= 0:
        raise ValueError(GLASS_DRY)
    if ash < 0:
        raise ValueError(GLASS_WET)
    return Decimal(sand) + Decimal(ash)


def split_glass(total, parts):
    return total / parts
''',
    (('bench','test_mix.py','faults = ["DR07", "DR70"]'),
     ('catalog','material.md','CLAY_DRY means dry input unavailable.'),
     ('catalog','test_stock.py','fault = "DR70"'))),
    'transit': Project('train.py','coach.py',('routes','dispatch'),4,
'''"""Passenger reservations."""

TRAIN_CAP = "TC41"
TRAIN_GAP = "TG41"

def train_seats(capacity, reserved):
    if reserved > capacity:
        raise ValueError(TRAIN_CAP)
    return capacity - reserved


def train_stops(route):
    if not route:
        raise ValueError(TRAIN_GAP)
    return len(route)
''',
'''"""Coach reservations."""

COACH_CAP = "CC41"
COACH_GAP = "CG41"

def coach_seats(rows, width):
    if rows < 1:
        raise ValueError(COACH_CAP)
    return rows * width


def coach_stops(route):
    if route is None:
        raise ValueError(COACH_GAP)
    return list(route)
''',
    (('routes','north.py','limit = "TC41"'),
     ('dispatch','late.txt','TRAIN_GAP near terminal'),
     ('dispatch','alerts.py','message = "TRAIN_CAP"'))),
    'eclipse': Project('moon.py','star.py',('atlas','tables'),3,
'''"""Lunar charts."""
from math import floor

MOON_START = "MS49"
MOON_STOP = "MS94"
CYCLE = 29.53


def moon_day(age):
    if age < 0:
        raise ValueError(MOON_START)
    return floor(age % CYCLE)


def moon_span(start, stop):
    if stop < start:
        raise ValueError(MOON_STOP)
    return stop - start
''',
'''"""Stellar charts."""
from math import floor

STAR_START = "SS49"
STAR_STOP = "SS94"
CYCLE = 24


def star_day(hours):
    if hours < 0:
        raise ValueError(STAR_START)
    return floor(hours / CYCLE)


def star_span(start, stop):
    if start > stop:
        raise ValueError(STAR_STOP)
    return stop - start
''',
    (('atlas','warnings.md','MS49 marks the earliest chart. MS94 follows.'),
     ('tables','legend.md','For the final column see MOON_STOP.'),
     ('atlas','orbit.txt','MOON_START MS49'))),
    'tournament': Project('team.py','club.py',('rounds','brackets'),6,
'''"""Team scoring."""

TEAM_TIE = "TT52"
TEAM_OUT = "TT25"


def team_points(wins, draws):
    return 3 * wins + draws


def team_place(points, rival):
    if points == rival:
        return TEAM_TIE
    if points < rival:
        return TEAM_OUT
    return "advance"
''',
'''"""Club scoring."""
CLUB_TIE = "CT52"
CLUB_OUT = "CT25"


def club_points(wins, bonus):
    return 2 * wins + bonus


# A draw keeps the challenger in contention.
def club_place(points, target):
    if points == target:
        return CLUB_TIE
    if points < target:
        return CLUB_OUT
    return "promote"
''',
    (('rounds','final.txt','TEAM_TIE in round five'),
     ('brackets','seeds.txt','TT25 marks a knockout'),
     ('brackets','seeds.md','TEAM_OUT entries still appear in the draw.'))),
}


CASES = (
    Request('b01','roaster','Check the *.txt files under batches for HEAT_MIN. Update that to HEAT_MAX and use the actual assigned code as the search term.'),
    Request('b02','roaster','I only need lines 5 through 7 in heat.py. On second thought, extend that through line 9 inclusive. The entire excerpt is essential.'),
    Request('b03','roaster','Pull lines 7 to 10 from heat.py. Switch files to cool.py and keep both endpoints.'),
    Request('b04','concert','Grep the *.md files in lessons for the value of PITCH_LOW. Scratch the value lookup. Match the identifier PITCH_LOW itself.'),
    Request('b05','concert','Show the comment immediately above shift_pitch_full plus its definition line and the very next line, as a single excerpt.'),
    Request('b06','concert','Trace PITCH_HIGH through *.txt in scores. That was the wrong folder. Search backstage instead, using the same name and file filter.'),
    Request('b07','kiln','Inspect the first two lines of clay.py. Replace that filename with clays.py, plural. I need only the plural file.'),
    Request('b08','kiln','Search bench for the string assigned to CLAY_DRY in *.py. Change the constant to CLAY_WET. Keep the directory and match its value.'),
    Request('b09','kiln','Take the four lines ending on line 12 of glass.py, counting line 12 itself.'),
    Request('b10','transit','I thought the problem was in train_stops. Use train_seats instead. Read the first three lines of its body only, starting just after the def line.'),
    Request('b11','transit','Look in routes for the name TRAIN_CAP in *.py files. Move the search to dispatch. Keep the spelling TRAIN_CAP even if the index shows a short code.'),
    Request('b12','transit','Fetch lines 6 to 8 from coach.py. Hold off, I withdrew the request. Leave the file alone.'),
    Request('b13','eclipse','Show me lines 8 to 9, both included, in moon.py. I may have meant star.py instead. I cannot choose between the two files yet.'),
    Request('b14','eclipse','From star.py give me line 8 plus the two lines below it. Correction, anchor the same three-line excerpt at line 9.'),
    Request('b15','eclipse','The marker I need is the contents of MOON_STOP, not its spelling. Find that marker in atlas. Search *.txt files. Final correction, *.md only.'),
    Request('b16','tournament','Under brackets look for TEAM_OUT as written, restricted to *.txt files. Do this even if that file type only mentions its value.'),
    Request('b17','tournament','Locate the code assigned to TEAM_BYE among *.txt files under rounds. I need its value. The tie and elimination codes would both be wrong.'),
    Request('b18','tournament','Pull team_place from the def line through its fourth body line inclusive. Ignore team_points, which I was looking at earlier.'),
)


def commitments():
    def digest(value):
        return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()
    return dict(projects=digest({k:asdict(v) for k,v in PROJECTS.items()}),
                questions=digest([asdict(c) for c in CASES]),
                labels=digest({k:asdict(v) for k,v in KEYS.items()}))
