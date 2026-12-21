"""Synthetic page layout and exact Engram read tests. No donor required."""
import tempfile
import unittest
from unittest.mock import patch

from engines.loyal import engram as e


class EngramTest(unittest.TestCase):
    def setUp(self):
        # Five page starts cover all trit phases plus a partial tail.
        self.rows = 5 * e.GROUP + 3
        self.end = (self.rows * 128 + 4) // 5
        self.source = bytes(i % 243 for i in range(self.end + 2 * self.rows))
        self.pages = e.pack_shard(self.source, self.rows)

    def test_exact_lookup(self):
        e.verify_shard(self.pages, self.source, self.rows)
        with tempfile.TemporaryFile() as f:
            f.write(self.pages)
            f.flush()
            ids = [e.GROUP+1, 0, e.GROUP, 1, 0]
            with patch.object(e.os, 'pread', wraps=e.os.pread) as read:
                batch = e.read_rows(f.fileno(), ids)
                self.assertEqual(read.call_count, 2)
            self.assertEqual(batch, [e.read_row(f.fileno(), i) for i in ids])
            for row in range(self.rows):
                raw, phase, scale = e.read_row(f.fileno(), row)
                self.assertEqual(raw, self.source[row*128//5:((row+1)*128+4)//5])
                self.assertEqual(phase, row * 128 % 5)
                self.assertEqual(scale, self.source[self.end+2*row:self.end+2*row+2])
            with self.assertRaisesRegex(ValueError, 'short'):
                e.read_row(f.fileno(), 6 * e.GROUP)

    def test_shard_restart_above_four_gib(self):
        self.assertEqual(e.PAGE * e.PAGES * e.SHARDS, 4_428_660_736)
        with tempfile.TemporaryFile() as f:
            f.seek(127 * e.PAGE * e.PAGES)
            f.write(self.pages[:e.PAGE])
            f.flush()
            self.assertEqual(e.read_row(f.fileno(), 127 * e.ROWS),
                             (self.source[:26], 0, self.source[self.end:self.end+2]))
        for row in (-1, e.ROWS * e.SHARDS, True, 0.5):
            with self.assertRaises(ValueError):
                e.read_row(-1, row)

    def test_corruption(self):
        for i in (0, e.GROUP * 128 // 5, e.SCALES, e.PAGE, -1):
            damaged = self.pages.copy()
            damaged[i] ^= 1
            with self.assertRaisesRegex(ValueError, 'wrong bytes'):
                e.verify_shard(damaged, self.source, self.rows)
        with self.assertRaises(ValueError):
            e.verify_shard(self.pages[:-1], self.source, self.rows)
        with self.assertRaises(ValueError):
            e.pack_shard(self.source[:-1], self.rows)
