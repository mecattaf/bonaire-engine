"""Simulated Linux input only. These tests never open an input device."""
import contextlib
import io
import struct
from pathlib import Path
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
