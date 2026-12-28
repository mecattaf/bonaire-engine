# SPDX-License-Identifier: GPL-3.0-only
"""Host boundary cases for the two dense labs. No model or GPU required."""

import json
import struct
import tempfile
from unittest import TestCase
from unittest.mock import Mock, patch
from pathlib import Path
from types import SimpleNamespace
from engines.docling.page import page
from engines.common.local_files import check_directory
import numpy as np
from engines.common.image_decode import ImageDecode, LIMIT, EOS, summarize
from engines.docling.decode import descriptors, layout, IMAGE_ID, VOCAB, rotations
from engines.docling.official import directory
from engines.vision.decode import descriptor, parse, V


class Fake(ImageDecode):
    def __init__(self):
        self.pos = 0
        self.limit = self.nimage = 0
        self.calls = []

    def step(self, tokens, head=True):
        self.calls.append((len(tokens), head))
        self.pos += len(tokens)
        if head:
            a = np.zeros(EOS + 1, dtype=np.float32)
            a[EOS if self.pos >= 10 else 1] = 1
            return a


class ImageTests(TestCase):
    def test_prefill(self):
        for width in range(1, 9):
            g = Fake()
            result = g.run([3] * 9, 3, width)
            self.assertEqual(result["output"], [1, EOS])
            self.assertEqual(sum(head for n, head in g.calls), 2)
            self.assertEqual(g.pos, 10)
        self.assertTrue(Fake().run([4] * LIMIT, 1, 8)["ended"])
        for n, k, width in [(LIMIT, 2, 8), (2, 0, 8), (1, 1, 9), (0, 1, 1)]:
            with self.assertRaises(ValueError):
                Fake().run([0] * n, k, width)

    def test_layout(self):
        self.assertEqual(len(set(n for n, cols, rows in layout())), 169)
        self.assertEqual(rotations().shape, (LIMIT, 128))
        self.assertTrue(np.all(rotations()[0, :64] == 1))
        for fn, token, vocab in [(descriptors, IMAGE_ID, VOCAB), (descriptor, -1, V)]:
            d, n = fn([14, token, 2, token, 13], 1, 3)
            self.assertEqual(n, 3)
            self.assertEqual(d[:, 1].tolist(), [0xFFFFFFFF, 1, 0xFFFFFFFF, 2] + [0xFFFFFFFF] * 4)
            for batch, first, end in [
                ([token], 1, 1),
                ([vocab], 0, 1),
                ([-2], 0, 2),
                ([True], 0, 1),
                ([2] * 9, 0, 1),
                ([], 0, 1),
                ([2], 2, 1),
            ]:
                with self.assertRaises(ValueError):
                    fn(batch, first, end)
        g = type(
            "D", (), {"buffers": {("k", 1): (None, 8), ("weight", "q"): (None, 16), "k": (None, 4)}}
        )()
        self.assertEqual(summarize(g), {"kv": 8, "weights": 16, "activation": 4, "total": 28})

    def test_vision_stream(self):
        row = np.arange(20480, dtype="<f4")
        a = struct.pack("<ii", 1, 15)
        image = struct.pack("<i", -1) + row.tobytes()
        tokens, features = parse(a + image + image + a)
        self.assertEqual(tokens, [15, -1, -1, 15])
        self.assertEqual(features.shape, (8, 2, 2560))
        self.assertEqual(features[7, 1, -1], 20479)
        for data in [
            b"",
            a,
            a + image,
            a + image[:-1],
            image + a + b"x",
            b"\x00" * 4,
            image + struct.pack("<ii", 1, V),
            struct.pack("<i", -LIMIT - 1),
            struct.pack("<if", -1, float("nan")) + image[8:] + a,
        ]:
            with self.assertRaises(ValueError):
                parse(data)

    def test_mlx_header(self):
        for dtype, size, first, last in [
            ("BF16", 6, 0, 6),
            ("U32", 12, 0, 12),
            ("BF16", 5, 0, 6),
            ("BF16", 6, 1, 6),
            ("BF16", 8, 0, 6),
        ]:
            data = json.dumps(
                {"x": {"dtype": dtype, "shape": [3], "data_offsets": [first, last]}}
            ).encode()
            with tempfile.TemporaryFile() as f:
                f.write(struct.pack("<Q", len(data)) + data + bytes(size))
                if size == last and not first:
                    self.assertEqual(directory(f)[0], len(data) + 8)
                else:
                    with self.assertRaises(ValueError):
                        directory(f)

    def test_work_directory(self):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name)
            with patch("engines.common.local_files.check_mount", side_effect=ValueError("remote")):
                with self.assertRaisesRegex(ValueError, "remote"):
                    page(SimpleNamespace(work=path))
                self.assertEqual(list(path.iterdir()), [])
            (path / "alias").symlink_to(path)
            with self.assertRaises(OSError):
                check_directory(path / "alias")

    def test_paged_features(self):
        for planes in (4, 8):
            g = ImageDecode()
            g.d = Mock()
            g.nimage = 7
            g.limit = 10
            data = np.arange(planes * 10 * 12, dtype=np.float32).reshape(planes, 10, 12)
            g.images(data, True)
            desc, end = descriptor([-1, 11, -1], 7, 10)
            g.stage(desc, end)
            g.d.sync.assert_called_once()
            self.assertEqual(g.d.write.call_count, planes)
            self.assertEqual(desc[:3, 1].tolist(), [0, 0xFFFFFFFF, 1])
            np.testing.assert_array_equal(g.tile[:, :2], data[:, 7:9])
            g.nimage = end
            with self.assertRaises(ValueError):
                g.stage(desc, 10)
            desc, end = descriptor([10, -1], 9, 10)
            g.stage(desc, end)
            self.assertIsNone(g.features)
            np.testing.assert_array_equal(g.tile[:, 0], data[:, 9])
            self.assertEqual(g.d.write.call_count, planes * 2)
