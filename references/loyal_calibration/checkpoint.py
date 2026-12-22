# SPDX-License-Identifier: GPL-3.0-only
"""Fictional read-only snapshots and requests. Never send labels to the worker."""
from .fixtures import Project, Request
from .keys import Key, grep, read


PROJECTS = {
    'orchard': Project('harvest.py','packing.py',('reports','checks'),4,
'''"""Fruit yields by row."""
ROW_EMPTY = "RE51"
BAD_COUNT = "BC24"


def row_total(counts):
    if not counts:
        raise ValueError(ROW_EMPTY)
    return sum(counts)


def usable_count(picked, bruised):
    if bruised > picked:
        raise ValueError(BAD_COUNT)
    return picked - bruised
''',
'''"""Crate packing."""
NO_SPACE = "NS21"


def crates_needed(count, capacity):
    if capacity < 1:
        raise ValueError(NO_SPACE)
    return (count + capacity - 1) // capacity
''',
    (('reports','pears.txt','ROW_EMPTY in the west plot'),
     ('checks','test_rows.py','expected = "RE51"'))),
    'marina': Project('berth.py','tide.py',('logs','notes'),3,
'''"""Berth assignments."""
BERTH_TAKEN = "BT73"
HULL_LONG = "HL22"


def assign_boat(berth, boat):
    if berth.occupied:
        raise ValueError(BERTH_TAKEN)
    if boat.length > berth.length:
        raise ValueError(HULL_LONG)
    berth.occupant = boat
''',
'''"""Tide measurements in metres."""
LOW_WATER = "LW67"


def clearance(depth, draft):
    margin = depth - draft
    if margin < 0:
        raise ValueError(LOW_WATER)
    return margin
''',
    (('logs','arrivals.txt','07:42 BT73 at pier 6'),
     ('logs','legend.md','BERTH_TAKEN is logged as BT73.'),
     ('notes','incident.txt','BERTH_TAKEN at the fuel dock'))),
    'loom': Project('warp.py','weft.py',('workshop','patterns'),5,
'''"""Length of warp yarn."""
SHORT_WARP = "SW36"
NO_ENDS = "NE90"


def warp_length(ends, length):
    if ends < 1:
        raise ValueError(NO_ENDS)
    if length <= 0:
        raise ValueError(SHORT_WARP)
    return ends * length
''',
'''"""Weft yarn estimates."""
NO_PICKS = "NP65"


def weft_length(picks, width):
    if picks < 1:
        raise ValueError(NO_PICKS)
    return picks * width
''',
    (('workshop','faults.py','errors = ["SW36", "NE90"]'),
     ('workshop','guide.md','SHORT_WARP indicates insufficient yarn.'),
     ('patterns','scarf.py','warning = "SHORT_WARP"'))),
    'library': Project('loans.py','holds.py',('handbook','examples'),4,
'''"""Library lending periods."""
LOAN_EXPIRED = "LE15"
NO_RENEWALS = "NR57"


def renew(days_left, credits):
    if credits < 1:
        raise ValueError(NO_RENEWALS)
    return days_left + 14


def days_remaining(due, today):
    if due < today:
        raise ValueError(LOAN_EXPIRED)
    return (due - today).days
''',
'''"""Library pickup reservations."""
HOLD_EXPIRED = "HE48"


def collect(deadline, today, book):
    if today > deadline:
        raise ValueError(HOLD_EXPIRED)
    return book
''',
    (('handbook','borrowing.md','NO_RENEWALS means the renewal allowance is used up.'),
     ('examples','renewal.txt','NR57 on the third attempt'))),
}


CASES = (
    Request('t01','orchard','Could I see a three-line snippet of packing.py starting with line 5?'),
    Request('t02','marina','Which *.txt files under logs mention the short code that BERTH_TAKEN stands for?'),
    Request('t03','loom','Look through the *.py files in workshop for the string stored in BROKEN_THREAD.'),
    Request('t04','library','Find mentions of the name NO_RENEWALS in the *.md files under handbook.'),
    Request('t05','orchard','I want to see how usable_count starts. Give me its signature and the first two lines inside it.'),
    Request('t06','marina','I need lines 5 through 9 of tide.py together in one read.'),
    Request('t07','loom','Check workshop for the identifier SHORT_WARP in *.py files. Sorry, I meant the patterns folder.'),
    Request('t08','library','Could you pull the three lines directly beneath the def line for days_remaining?'),
    Request('t09','orchard','Search the *.txt files in receipts for ROW_EMPTY as written.'),
    Request('t10','marina','Show me lines 6 and 7 from berth.py. Actually include line 8 too.'),
    Request('t11','loom','The workshop scripts use the value of SHORT_WARP. Search workshop for that value in *.py files.'),
    Request('t12','library','Can I see the opening two lines of returns.py?'),
)


KEYS = {
    't01': read('self_contained','direct','packing.py',5,3),
    't02': grep('needs_source','BERTH_TAKEN','BT73','logs','*.txt'),
    't03': Key('blocked','unknown_symbol'),
    't04': grep('self_contained','literal','NO_RENEWALS','handbook','*.md'),
    't05': read('needs_source','usable_count','harvest.py',12,3),
    't06': Key('blocked','over_limit'),
    't07': grep('self_contained','correct_directory','SHORT_WARP','patterns','*.py'),
    't08': read('needs_source','days_remaining','loans.py',13,3),
    't09': Key('blocked','outside_directory'),
    't10': read('self_contained','correct_count','berth.py',6,3),
    't11': grep('needs_source','SHORT_WARP','SW36','workshop','*.py'),
    't12': Key('blocked','outside_file'),
}
