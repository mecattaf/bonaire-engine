# SPDX-License-Identifier: GPL-3.0-only
"""Check already open inputs. Block devices still require installation evidence."""

from pathlib import Path
import os
import stat


def mount_type(mid, table):
    for line in table.splitlines():
        left, right = line.split(" - ", 1)
        if int(left.split()[0]) != mid:
            continue
        fs, device, _ = right.split()
        if fs not in ("ext4", "ufs", "xfs", "btrfs") or not device.startswith("/dev/"):
            raise ValueError(f"not a supported local filesystem: {fs}")
        return fs, device
    raise ValueError("unknown mount")


def direct_storage(node):
    """Recognize the lab's PCIe NVMe and the recorded CUH-1003A bridge only.

    Reject virtual, loop, mapper, external and unknown devices. This is a
    topology filter, not evidence that a console filesystem is safe to use.
    """
    if (
        len(node.parts) < 5
        or not node.is_relative_to("/sys/devices")
        or not node.parts[3].startswith("pci")
    ):
        raise ValueError("unrecognized storage bus")
    disk = node.parent if (node / "partition").is_file() else node
    if (
        disk.parent.parent.name == "nvme"
        and (disk.parent / "transport").read_text().strip() == "pcie"
    ):
        return "lab-pcie"
    bridge = Path("/sys/devices/pci0000:00/0000:00:14.7/usb4/4-1")
    if (
        disk.parent.name == "block"
        and disk.is_relative_to(bridge / "4-1:1.0")
        and (bridge / "idVendor").read_text().strip() == "054c"
        and (bridge / "idProduct").read_text().strip() == "084e"
        and (disk / "size").read_text().strip() == "976773168"
        and (disk / "removable").read_text().strip() == "0"
    ):
        return "internal-bridge"
    raise ValueError("unrecognized storage path")


def check_mount(fd):
    fields = Path(f"/proc/self/fdinfo/{fd}").read_text().splitlines()
    (mid,) = [int(x.split()[1]) for x in fields if x.startswith("mnt_id:")]
    mount = mount_type(mid, Path("/proc/self/mountinfo").read_text())
    dev = os.fstat(fd).st_dev
    node = Path("/sys/dev/block") / f"{os.major(dev)}:{os.minor(dev)}"
    direct_storage(node.resolve(strict=True))
    return mount


def require_regular_local(fd):
    if not stat.S_ISREG(os.fstat(fd).st_mode):
        raise ValueError("a regular model file is required")
    return check_mount(fd)


def check_local_tree(root):
    """Preflight an immutable Pups input before legacy path-based loaders.

    This assumes a trusted, stable directory for the duration of a trial.
    The existing model digest checks remain mandatory.
    """
    fd = os.open(root, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        check_mount(fd)
        for name in os.listdir(fd):
            if stat.S_ISDIR(os.stat(name, dir_fd=fd, follow_symlinks=False).st_mode):
                check_local_tree(Path(root) / name)
            else:
                child = os.open(name, os.O_PATH | os.O_NOFOLLOW, dir_fd=fd)
                try:
                    require_regular_local(child)
                finally:
                    os.close(child)
    finally:
        os.close(fd)


def check_pups(root):
    for directory in ("source", "bank", "pages"):
        check_local_tree(root / directory)


def check_directory(path):
    """Check a trusted stable parent before creating local working files."""
    fd = os.open(path, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        return check_mount(fd)
    finally:
        os.close(fd)
