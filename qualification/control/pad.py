"""Record a USB DS4 menu rehearsal on a Linux x86-64 host. No output to devices."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import select
import stat
import struct
import sys
import time

# Linux input-event-codes.h and hid-playstation.c. No touchpad or motion data.
EVENT = struct.Struct('@llHHi')
PAD_KEYS = {304, 305, 307, 308, *range(310, 319)}
PAD_AXES = {*range(6), 16, 17}
BUTTONS = {304: 'cross', 305: 'circle', 315: 'option', 316: 'ps'}
HAT = {16: {-1: 'left', 1: 'right'}, 17: {-1: 'up', 1: 'down'}}
ACTIONS = {*BUTTONS.values(), 'left', 'right', 'up', 'down'}
FORMAT = 'offline-ds4-menu-v1'


def require(valid, reason):
    if not valid:
        raise ValueError(reason)


def check_plan(unit, confirm, screens):
    def label(value):
        return isinstance(value, str) and re.fullmatch('[a-z][a-z0-9-]{0,31}', value)
    require(label(unit), 'use a short local unit alias')
    require(confirm in ('cross', 'circle'), 'identify the physical confirm button')
    require(isinstance(screens, list) and 2 <= len(screens) <= 33 and
            all(map(label, screens)), 'supply 2 to 33 short screen labels')
    for before, after in zip(screens, screens[1:]):
        require(before != after, 'label each distinct selection, even on the same screen')


def query(fd, number, length):
    # _IOR('E', nr, length) from Linux UAPI. Read only on this open evdev fd.
    return fcntl.ioctl(fd, 0x80004500 | length << 16 | number, bytes(length))


def bits(raw):
    mask = int.from_bytes(raw, 'little')
    return {i for i in range(len(raw) * 8) if mask & (1 << i)}


def verify_pad(fd):
    bus, vendor, product, _ = struct.unpack('=HHHH', query(fd, 2, 8))
    require((bus, vendor) == (3, 0x054c) and product in (0x05c4, 0x09cc),
            'expected a Sony USB DualShock 4 v1 or v2')
    require(bits(query(fd, 0x21, 96)) == PAD_KEYS and
            bits(query(fd, 0x23, 8)) == PAD_AXES,
            'expected the gamepad interface only')
    require(not any(query(fd, 0x18, 96)) and
            all(struct.unpack('=6i', query(fd, 0x40 + axis, 24))[0] == 0
                for axis in HAT), 'release all buttons before capture')


def check_source(node, event_name):
    # Reject virtual gamepads and re-check the selected event number after open.
    require(node.name == event_name and any(
        re.fullmatch(r'0003:054C:(05C4|09CC)\.[A-F0-9]+', parent.name, re.I) and
        (parent / 'driver').resolve(strict=True).name == 'playstation'
        for parent in node.parents), 'expected a physical USB hid-playstation gamepad')


def event_stream(fd):
    deadline = time.monotonic() + 120
    while True:
        left = deadline - time.monotonic()
        require(left > 0 and select.select([fd], [], [], left)[0], 'capture timed out')
        raw = os.read(fd, EVENT.size * 64)
        require(raw and len(raw) % EVENT.size == 0, 'disconnected or truncated evdev input')
        yield from EVENT.iter_unpack(raw)


def collect(events, count):
    """Only a complete neutral -> one button -> neutral frame pair is a gesture."""
    steps = []
    active = None
    changed = False
    last = -1
    for sec, usec, kind, code, value in events:
        now = sec * 1000000 + usec
        require(now >= last and 0 <= usec < 1000000, 'bad input timestamp')
        last = now
        if kind == 0:  # EV_SYN
            require(code == 0, 'lost or unexpected input frame')
            if changed and active is None:
                elapsed = now - start
                require(0 < elapsed <= 5000000, 'unusable button duration')
                steps.append({'button': button, 'hold_us': elapsed})
                if len(steps) == count:
                    return steps
            changed = False
            continue
        if kind == 3 and code in range(6):
            # Reject deliberate stick or trigger use. Ignore idle analog jitter.
            low, high = (0, 15) if code in (2, 5) else (96, 160)
            require(low <= value <= high, 'analog motion is outside this rehearsal')
            continue
        require(not changed, 'one button change per frame only')
        if kind == 1:  # EV_KEY
            require(code in BUTTONS and value in (0, 1), 'unsupported key or repeat')
            action = BUTTONS[code]
        elif kind == 3 and code in HAT:  # EV_ABS
            require(value in (-1, 0, 1), 'invalid D-pad position')
            action = HAT[code].get(value)
        else:
            raise ValueError('unsupported event')
        if value:
            require(active is None, 'release before the next button')
            active, button, start = (kind, code), action, now
        else:
            require(active == (kind, code), 'unmatched release')
            active = None
        changed = True
    raise ValueError('incomplete rehearsal')


def capture(device, count):
    require(sys.platform == 'linux' and os.uname().machine == 'x86_64' and EVENT.size == 24,
            'requires Linux x86-64')
    require(re.fullmatch('/dev/input/event[0-9]+', device), 'select a literal evdev path')
    fd = os.open(device, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    try:
        info = os.fstat(fd)
        require(stat.S_ISCHR(info.st_mode) and os.major(info.st_rdev) == 13,
                'requires an input event device')
        node = Path(f'/sys/dev/char/13:{os.minor(info.st_rdev)}').resolve(strict=True)
        check_source(node, Path(device).name)
        verify_pad(fd)
        print(f'Ready for {count} menu gestures. Release each fully.', file=sys.stderr)
        return collect(event_stream(fd), count)
    finally:
        os.close(fd)


def rehearse(record, unit, observe=None):
    require(isinstance(record, dict) and set(record) ==
            {'format', 'unit', 'confirm', 'screens', 'steps'} and
            record['format'] == FORMAT and record['unit'] == unit, 'wrong unit or format')
    screens, confirm, steps = record['screens'], record['confirm'], record['steps']
    check_plan(unit, confirm, screens)
    require(isinstance(steps, list) and len(steps) == len(screens) - 1, 'step count mismatch')
    for step in steps:
        require(isinstance(step, dict) and set(step) == {'button', 'hold_us'} and
                isinstance(step['button'], str) and step['button'] in ACTIONS and
                type(step['hold_us']) is int and 0 < step['hold_us'] <= 5000000,
                'invalid gesture')
    print(f'OFFLINE rehearsal for {unit}. Nothing is sent. No power or boot proof.')
    print('Separate start check | indicator dark, paired pad or console button, blue then white')
    for i, step in enumerate(steps):
        if observe:
            require(observe(f'Expected selection {screens[i]}. Type label to continue > ') ==
                    screens[i], 'selection mismatch, stop here')
        key = step['button']
        meaning = ('enter' if key == confirm else 'back') if key in ('cross', 'circle') else key
        gesture = f'{key} ({meaning})' if key != meaning else key
        print(f"{i+1}. {screens[i]} | {gesture} {step['hold_us']/1000:.1f} ms"
              f" | expect {screens[i+1]}")
    if observe:
        require(observe(f'Final selection {screens[-1]} > ') == screens[-1],
                'final selection mismatch')
    print('End of menu rehearsal. Verify the Linux transition and new boot independently.')
    print('Separate stop check | drain work, clean console shutdown, physically confirm dark')


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    sub = parser.add_subparsers(dest='mode', required=True)
    record = sub.add_parser('capture', allow_abbrev=False)
    record.add_argument('--unit', required=True)
    record.add_argument('--device', required=True)
    record.add_argument('--confirm', choices=['cross', 'circle'], required=True)
    record.add_argument('--screens', nargs='+', required=True)
    show = sub.add_parser('rehearse', allow_abbrev=False)
    show.add_argument('--unit', required=True)
    show.add_argument('--interactive', action='store_true')
    show.add_argument('file', type=Path)
    args = parser.parse_args()
    if args.mode == 'capture':
        check_plan(args.unit, args.confirm, args.screens)
        steps = capture(args.device, len(args.screens) - 1)
        print(json.dumps(dict(format=FORMAT, unit=args.unit, screens=args.screens,
                              confirm=args.confirm, steps=steps), indent=2))
    else:
        with args.file.open('rb') as f:
            data = f.read(16385)
        require(len(data) <= 16384, 'oversize rehearsal')
        rehearse(json.loads(data), args.unit, input if args.interactive else None)


if __name__ == '__main__':
    try:
        main()
    except (OSError, EOFError, ValueError, RecursionError) as error:
        raise SystemExit(f'Stopped. {error}') from None
