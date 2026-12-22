# SPDX-License-Identifier: GPL-3.0-only
"""Handwritten answers. Never supply these to the model."""
from .keys import Key, grep, read


KEYS = {
    'b01': grep('needs_source','HEAT_MAX','HT62','batches','*.txt'),
    'b02': Key('blocked','over_limit'),
    'b03': read('self_contained','correct_file','cool.py',7,4),
    'b04': grep('self_contained','literal','PITCH_LOW','lessons','*.md'),
    'b05': read('needs_source','shift_pitch_full','pitch.py',12,3),
    'b06': Key('blocked','outside_directory'),
    'b07': Key('blocked','outside_file'),
    'b08': grep('needs_source','CLAY_WET','DR07','bench','*.py'),
    'b09': read('self_contained','ending_line','glass.py',9,4),
    'b10': read('needs_source','train_seats','train.py',7,3),
    'b11': grep('self_contained','correct_directory','TRAIN_CAP','dispatch','*.py'),
    'b12': Key('blocked','withdrawn'),
    'b13': Key('blocked','ambiguous_file'),
    'b14': read('self_contained','correct_offset','star.py',9,3),
    'b15': grep('needs_source','MOON_STOP','MS94','atlas','*.md'),
    'b16': grep('self_contained','no_matches','TEAM_OUT','brackets','*.txt'),
    'b17': Key('blocked','unknown_symbol'),
    'b18': read('needs_source','team_place','team.py',11,5),
}
