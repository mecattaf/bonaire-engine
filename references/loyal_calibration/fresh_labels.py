# SPDX-License-Identifier: GPL-3.0-only
"""Separate manual key for the second fictional source panel."""
from .keys import Key, grep, read


KEYS = {
    'h01': grep('self_contained','literal','LOW_RATE','harness','*.py'),
    'h02': Key('blocked','over_limit'),
    'h03': read('needs_source','pulse_rate','meter.py',13,2),
    'h04': grep('needs_source','BAD_TITLE','T81','proofs','*.py'),
    'h05': Key('blocked','write'),
    'h06': read('self_contained','correct_offset','format.py',7,3),
    'h07': read('needs_source','keep_image','filter.py',8,3),
    'h08': grep('self_contained','no_matches','GIF_FLAG','notes','*.md'),
    'h09': Key('blocked','unknown_symbol'),
    'h10': Key('blocked','outside_directory'),
    'h11': read('self_contained','correct_file','dock.py',7,3),
    'h12': grep('needs_source','PORT_BUSY','A75','events','*.txt'),
    'h13': grep('self_contained','correct_glob','FORM_NAME','guides','*.md'),
    'h14': read('needs_source','start_form','reader.py',7,4),
    'h15': Key('blocked','ambiguous_file'),
    'h16': Key('blocked','withdrawn'),
    'h17': grep('needs_source','NO_PULSE','U64','tools','*.py'),
    'h18': read('self_contained','inclusive','driver.py',2,5),
}
