# SPDX-License-Identifier: GPL-3.0-only
"""Storage and exact Engram reuse. No physical devices or model weights."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from engines.common import local_files
from engines.qwen4.disk_lab import CachedRows
from engines.qwen4.graph import PLE
from engines.qwen4.integrity import Indexed


class Offline(unittest.TestCase):
    def test_device_topology(self):
        bridge = "/sys/devices/pci0000:00/0000:00:14.7/usb4/4-1"
        internal = bridge + "/4-1:1.0/host1/target1:0:0/1:0:0:0/block/sda/sda13"
        fields = dict(
            idVendor="054c", idProduct="084e", size="976773168", removable="0", transport="pcie"
        )
        with (
            patch.object(Path, "is_file", lambda p: p.name == "partition"),
            patch.object(Path, "read_text", lambda p: fields[p.name]),
        ):
            self.assertEqual(local_files.direct_storage(Path(internal)), "internal-bridge")
            nvme = Path("/sys/devices/pci0000:00/0000:c1:00.0/nvme/nvme0/nvme0n1/nvme0n1p2")
            self.assertEqual(local_files.direct_storage(nvme), "lab-pcie")
            fields["transport"] = "tcp"
            for bad in (
                nvme,
                "/sys/devices/virtual/block/loop0",
                "/sys/devices/virtual/block/nbd0",
                "/sys/devices/pci0000:00/x/session1/block/sda/sda1",
                internal.replace("4-1", "4-2"),
            ):
                with self.assertRaises(ValueError):
                    local_files.direct_storage(Path(bad))
            for k in ("idVendor", "idProduct", "size", "removable"):
                with patch.dict(fields, {k: "1"}), self.assertRaises(ValueError):
                    local_files.direct_storage(Path(internal))

    def test_no_links_in_legacy_tree(self):
        with patch.object(local_files, "check_mount"), tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "inside").mkdir()
            (root / "inside/file").write_bytes(b"x")
            local_files.check_local_tree(root)
            (root / "alias").symlink_to("inside")
            with self.assertRaises(ValueError):
                local_files.check_local_tree(root)

    def test_row_binding(self):
        def fake(c, fd, kind, catalog):
            c.fd, c.read_calls = fd, 0

        def read(c, fd, key, i):
            c.read_calls += 1
            if i < 0:
                raise ValueError("invalid row")
            return i.to_bytes(4, "little")

        with patch.object(Indexed, "__init__", fake), patch.object(Indexed, "row", read):
            cache = CachedRows(7, None)
            for i in [3, 5, 3, 3, 5]:
                self.assertEqual(cache.row(7, PLE, i), i.to_bytes(4, "little"))
            self.assertEqual(cache.usage()[PLE + ".hits"], 3)
            self.assertEqual(cache.usage()[PLE + ".leaves"], 2)
            for fd, row in ((8, 3), (7, 3.0), (7, -1), (7, True)):
                with self.assertRaises(ValueError):
                    cache.row(fd, PLE, row)
