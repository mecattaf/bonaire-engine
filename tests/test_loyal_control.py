"""Simulated Linux input only. These tests never open an input device."""
import contextlib
import io
import json
import os
import stat
import struct
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from qualification.control import pad


def frame(usec, kind, code, value):
    return [(1, usec, kind, code, value), (1, usec, 0, 0, 0)]


def mask(keys, size):
    return sum(1 << key for key in keys).to_bytes(size, 'little')


def card():
    return dict(format=pad.FORMAT, unit='original-1', confirm='circle',
                screens=['home', 'functions', 'home'],
                steps=[dict(button='up', hold_us=120000),
                       dict(button='cross', hold_us=99000)])


def framed_card():
    return dict(card(), format=pad.FRAME_FORMAT, frames=[
        [3, 17, -1, 0, 10], [3, 17, 0, 119990, 120000],
        [1, 304, 1, 0, 0], [1, 304, 0, 99000, 99000]])


class ControlTest(unittest.TestCase):
    def setUp(self):
        self.replies = {
            0x80084502: struct.pack('=HHHH', 3, 0x054c, 0x05c4, 1),
            0x80604521: mask([304, 305, 307, 308, *range(310, 319)], 96),
            0x80084523: mask([0, 1, 2, 3, 4, 5, 16, 17], 8),
            0x80604518: bytes(96),
            0x80184550: bytes(24),
            0x80184551: bytes(24),
        }
        for axis in range(6):
            value = 0 if axis in (2, 5) else 128
            self.replies[0x80184540 + axis] = struct.pack('=6i', value, 0, 255, 0, 0, 0)

    def check_device(self):
        def answer(fd, request, payload):
            self.assertEqual(fd, 71)
            data = self.replies[request]
            self.assertEqual(payload, bytes(len(data)))
            return data
        with patch.object(pad.fcntl, 'ioctl', side_effect=answer):
            pad.verify_pad(71)

    def test_usb_pad(self):
        self.check_device()
        self.replies[0x80084502] = struct.pack('=HHHH', 3, 0x054c, 0x09cc, 1)
        self.check_device()

    def test_initial_analog_and_stream_use_same_limits(self):
        for axis in range(6):
            request = 0x80184540 + axis
            low, high = (0, 15) if axis in (2, 5) else (96, 160)
            for value in (low-1, low, high, high+1):
                reply = struct.pack('=6i', value, 0, 255, 0, 0, 0)
                data = frame(0, 3, axis, value) + frame(10, 3, 17, -1) + frame(20, 3, 17, 0)
                with self.subTest(axis=axis, value=value), patch.dict(self.replies, {request: reply}):
                    if low <= value <= high:
                        self.check_device()
                        self.assertEqual(pad.collect(data, 1), [dict(button='up', hold_us=10)])
                    else:
                        with self.assertRaisesRegex(ValueError, 'center sticks'):
                            self.check_device()
                        with self.assertRaisesRegex(ValueError, 'analog motion'):
                            pad.collect(data, 1)
            reply = struct.pack('=6i', low, 0, 1023, 0, 0, 0)
            with patch.dict(self.replies, {request: reply}), self.assertRaisesRegex(ValueError, 'range'):
                self.check_device()

    def test_capture_path_refuses_held_axis_before_ready(self):
        # All device operations, including the initial open, are synthetic.
        node = Path('/sys/devices/usb1/1-2/1-2:1.0/0003:054C:05C4.0002/input/input8/event7')
        driver = Path('/sys/bus/hid/drivers/playstation')
        info = SimpleNamespace(st_mode=stat.S_IFCHR, st_rdev=os.makedev(13, 71))
        events = (frame(10, 3, 17, -1) + frame(100010, 3, 17, 0) +
                  frame(200000, 3, 17, 1) + frame(299000, 3, 17, 0))
        raw = b''.join(pad.EVENT.pack(*e) for e in events)
        for held in (True, False):
            responses = self.replies.copy()
            if held:
                responses[0x80184545] = struct.pack('=6i', 80, 0, 255, 0, 0, 0)
            frames = []
            with (self.subTest(held=held), contextlib.redirect_stderr(io.StringIO()) as err,
                  patch.object(pad.sys, 'platform', 'linux'),
                  patch.object(pad.os, 'uname', return_value=SimpleNamespace(machine='x86_64')),
                  patch.object(pad.os, 'open', return_value=71) as op,
                  patch.object(pad.os, 'close') as close,
                  patch.object(pad.os, 'fstat', return_value=info),
                  patch.object(Path, 'resolve', side_effect=[node, driver]),
                  patch.object(pad.fcntl, 'ioctl', side_effect=lambda fd, q, data: responses[q]),
                  patch.object(pad.select, 'select', return_value=([71], [], [])) as wait,
                  patch.object(pad.os, 'read', return_value=raw) as read):
                if held:
                    with self.assertRaisesRegex(ValueError, 'center sticks'):
                        pad.capture('/dev/input/event7', 2, frames)
                    wait.assert_not_called()
                    read.assert_not_called()
                    self.assertEqual(frames, [])
                    self.assertNotIn('Ready', err.getvalue())
                else:
                    steps = pad.capture('/dev/input/event7', 2, frames)
                    self.assertEqual(steps, [dict(button='up', hold_us=100000),
                                             dict(button='down', hold_us=99000)])
                    pad.check_frames(frames, steps)
                    self.assertEqual(len(frames), 4)
                    self.assertIn('Ready', err.getvalue())
                op.assert_called_once_with('/dev/input/event7', os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
                close.assert_called_once_with(71)

    def test_wrong_device_or_held_input(self):
        for request, reply in [
            (0x80084502, struct.pack('=HHHH', 5, 0x054c, 0x05c4, 1)),
            (0x80084502, struct.pack('=HHHH', 3, 0x054c, 0x0ce6, 1)),
            (0x80084502, struct.pack('=HHHH', 3, 0x1234, 0x05c4, 1)),
            (0x80604521, mask(pad.PAD_KEYS | {30}, 96)),
            (0x80604521, mask([272], 96)),
            (0x80084523, mask([0, 1, 2], 8)),
            (0x80604518, mask([316], 96)),
            (0x80184550, struct.pack('=6i', -1, -1, 1, 0, 0, 0)),
        ]:
            with self.subTest(request=request), patch.dict(self.replies, {request: reply}):
                with self.assertRaises(ValueError):
                    self.check_device()

    def test_reject_arbitrary_paths(self):
        with patch.object(pad.os, 'open') as op:
            for path in ('/dev/input/by-id/pad', '/dev/input/event1/../event0', '/tmp/event3'):
                with self.assertRaises(ValueError):
                    pad.capture(path, 1)
            op.assert_not_called()

    def test_virtual_or_mismatched_event(self):
        node = Path('/sys/devices/usb1/1-2/1-2:1.0/0003:054C:05C4.0002/input/input8/event7')
        with patch.object(Path, 'resolve', return_value=Path('/sys/bus/hid/drivers/playstation')):
            pad.check_source(node, 'event7')
            with self.assertRaises(ValueError):
                pad.check_source(node, 'event8')
            with self.assertRaises(ValueError):
                pad.check_source(Path('/sys/devices/virtual/input/input8/event7'), 'event7')
        with patch.object(Path, 'resolve', return_value=Path('/sys/bus/hid/drivers/hid-generic')):
            with self.assertRaises(ValueError):
                pad.check_source(node, 'event7')

    def test_binary_frames(self):
        events = (frame(10, 3, 0, 130) + frame(100, 3, 17, -1) +
                  frame(120100, 3, 17, 0) + frame(200000, 1, 304, 1) +
                  frame(299000, 1, 304, 0))
        data = b''.join(pad.EVENT.pack(*e) for e in events)
        with patch.object(pad.select, 'select', return_value=([71], [], [])), \
                patch.object(pad.os, 'read', side_effect=[data[:48], data[48:]]):
            self.assertEqual(pad.collect(pad.event_stream(71), 2), card()['steps'])

    def test_all_menu_controls(self):
        for kind, code, value, button in [
                (3, 16, -1, 'left'), (3, 16, 1, 'right'), (3, 17, 1, 'down'),
                (1, 305, 1, 'circle'), (1, 315, 1, 'option'), (1, 316, 1, 'ps')]:
            data = frame(0, kind, code, value) + frame(10, kind, code, 0)
            self.assertEqual(pad.collect(data, 1), [{'button': button, 'hold_us': 10}])

    def test_filtered_frames_and_relative_times(self):
        events = (frame(10, 3, 0, 130) +
                  [(1, 900000, 3, 17, -1), (1, 900010, 0, 0, 0),
                   (2, 19990, 3, 17, 0), (2, 20000, 0, 0, 0)] +
                  frame(0, 1, 304, 1) + frame(99000, 1, 304, 0))
        events[-4:] = [(90, *row[1:]) for row in events[-4:]]
        frames = []
        steps = pad.collect(events, 2, frames)
        self.assertEqual(steps, framed_card()['steps'])
        self.assertEqual(frames, framed_card()['frames'])
        pad.check_frames(frames, steps)
        for duration in (1, 5000000):
            pad.check_frames([[3, 16, -1, 0, 0], [3, 16, 0, duration, duration]],
                             [dict(button='left', hold_us=duration)])

    def test_frame_validation_fails_before_output(self):
        def malformed():
            for index, field, value in [
                    (0, 1, 16), (0, 2, 1), (1, 2, 1), (1, 1, 16), (1, 4, 120001),
                    (0, 3, 1), (0, 4, 120000), (0, 3, -1), (3, 4, 5000001),
                    (2, 2, True), (2, 1, 30), (2, 2, 2), (3, 1, 305), (2, 0, 0)]:
                record = framed_card()
                record['frames'][index][field] = value
                yield record
            for frames in ([], None, framed_card()['frames'][:-1],
                           framed_card()['frames'] + [[1, 304, 1, 0, 0]],
                           [[], [], [], []]):
                yield dict(framed_card(), frames=frames)
            yield dict(card(), format=pad.FRAME_FORMAT)
            yield dict(framed_card(), format=pad.FORMAT)
        for record in malformed():
            with self.subTest(record=record), contextlib.redirect_stdout(io.StringIO()) as out:
                with self.assertRaises(ValueError):
                    pad.rehearse(record, 'original-1', lambda _: self.fail('unexpected prompt'))
                self.assertEqual(out.getvalue(), '')

    def test_sequence_requires_releases_and_separate_expectation(self):
        for record, expected in [(card(), ['up', 'cross']), (framed_card(), ['up']),
                                 (framed_card(), ['up', 'circle']), (framed_card(), ['cross', 'up'])]:
            with self.subTest(expected=expected), contextlib.redirect_stdout(io.StringIO()) as out:
                with self.assertRaises(ValueError):
                    pad.rehearse(record, 'original-1', expected=expected)
                self.assertEqual(out.getvalue(), '')
        with self.assertRaises(ValueError):
            json.loads('{"code":17,"code":16}', object_pairs_hook=pad.unique_fields)

    def test_blind_does_not_prompt_with_targets_or_directions(self):
        for record in (card(), framed_card()):
            seen = []
            def observe(prompt):
                seen.append(prompt)
                return record['screens'][len(seen)-1]
            with contextlib.redirect_stdout(io.StringIO()) as out:
                pad.rehearse(record, 'original-1', observe, blind=True)
            self.assertEqual(len(seen), 3)
            for hint in ('home', 'functions', 'cross', '120.0 ms'):
                self.assertNotIn(hint, out.getvalue() + ' '.join(seen))
            with self.assertRaises(ValueError):
                pad.rehearse(record, 'original-1', blind=True)
            for labels in (['home', 'wrong'], ['home', 'functions', 'wrong']):
                with contextlib.redirect_stdout(io.StringIO()) as out, self.assertRaises(ValueError):
                    replies = iter(labels)
                    pad.rehearse(record, 'original-1', lambda _: next(replies), blind=True)
                self.assertNotIn('agree', out.getvalue())

    def test_frame_example_and_legacy_cli(self):
        directory = Path(pad.__file__).parent
        argv = ['pad.py', 'rehearse', '--unit', 'example']
        with contextlib.redirect_stdout(io.StringIO()) as out, \
                patch.object(pad.sys, 'argv', [*argv, str(directory/'example.json')]):
            pad.main()
        self.assertIn('expect functions', out.getvalue())
        argv += ['--blind', '--expect', 'up,down', str(directory/'example-frames.json')]
        with contextlib.redirect_stdout(io.StringIO()) as out, \
                patch.object(pad.sys, 'argv', argv), \
                patch('builtins.input', side_effect=['home', 'functions', 'home']), \
                patch.object(pad.os, 'open') as op:
            pad.main()
        op.assert_not_called()
        self.assertIn('Typed labels agree', out.getvalue())

    def test_capture_cli_uses_only_simulated_frames(self):
        def simulated(device, count, frames=None):
            self.assertEqual((device, count), ('/dev/input/event7', 2))
            if frames is not None:
                frames.extend(framed_card()['frames'])
            return card()['steps']
        argv = ['pad.py', 'capture', '--unit', 'original-1', '--device', '/dev/input/event7',
                '--confirm', 'circle', '--screens', 'home', 'functions', 'home']
        for flags, record in [([], card()), (['--record-frames'], framed_card())]:
            with contextlib.redirect_stdout(io.StringIO()) as out, \
                    patch.object(pad.sys, 'argv', argv + flags), \
                    patch.object(pad, 'capture', side_effect=simulated):
                pad.main()
            self.assertEqual(json.loads(out.getvalue()), record)

    def test_drop_repeat_chord_partial_and_disconnect(self):
        press = frame(10, 1, 304, 1)
        for data in [
            press, press + frame(9, 1, 304, 0), press + frame(20, 1, 304, 0)[:-1],
            press + frame(20, 0, 3, 0), press + frame(20, 1, 304, 2),
            press + frame(20, 1, 305, 0), press + frame(20, 1, 305, 1),
            press + [(7, 0, 1, 304, 0), (7, 0, 0, 0, 0)],
            frame(10, 3, 16, 1) + frame(20, 3, 17, -1),
            frame(10, 3, 16, 1) + frame(20, 3, 16, -1),
            frame(10, 1, 30, 1), frame(10, 3, 0, 240), frame(10, 3, 5, 70)
        ]:
            with self.subTest(data=data), self.assertRaises(ValueError):
                pad.collect(data, 1)
        with patch.object(pad.select, 'select', return_value=([71], [], [])), \
                patch.object(pad.os, 'read', return_value=b''), self.assertRaises(ValueError):
            next(pad.event_stream(71))

    def test_dry_run_and_wrong_screen(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            labels = iter(['home', 'functions', 'home'])
            pad.rehearse(card(), 'original-1', lambda _: next(labels))
        self.assertIn('cross (back)', out.getvalue())
        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaisesRegex(ValueError, 'mismatch'):
            labels = iter(['home', 'unexpected'])
            pad.rehearse(card(), 'original-1', lambda _: next(labels))
        self.assertNotIn('cross', out.getvalue())
        with contextlib.redirect_stdout(out), self.assertRaisesRegex(ValueError, 'final'):
            labels = iter(['home', 'functions', 'wrong'])
            pad.rehearse(card(), 'original-1', lambda _: next(labels))

    def test_invalid_steps_or_unit_never_print(self):
        for change in [dict(unit='original-2'), dict(confirm='unknown'), dict(address='example'),
                       dict(screens=['wrong count']), dict(screens=['a', 'a', 'c']),
                       dict(steps=[card()['steps'][0], dict(button='up', hold_us=True)]),
                       dict(steps=[card()['steps'][0], dict(button='wake', hold_us=111)])]:
            out = io.StringIO()
            with contextlib.redirect_stdout(out), self.assertRaises(ValueError):
                pad.rehearse(dict(card(), **change), 'original-1')
            self.assertEqual(out.getvalue(), '')
