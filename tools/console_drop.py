#!/usr/bin/env python3
"""Assemble a relocatable console preview from statically linked host tools.

Build on Strix. This does not upload, install, flash or execute on a console.
The source revision and manifest describe which gates remain open.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import shutil
import stat
import struct
import subprocess
import tarfile
import tempfile

def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def require_static(path):
    with path.open("rb") as f:
        head = f.read(64)
        if head[:6] != b"\x7fELF\x02\x01" or struct.unpack_from("<H", head, 18)[0] != 62:
            raise ValueError(f"{path}: x86_64 little-endian ELF required")
        offset = struct.unpack_from("<Q", head, 32)[0]
        size, count = struct.unpack_from("<HH", head, 54)
        for i in range(count):
            f.seek(offset + size * i)
            kind = struct.unpack("<I", f.read(4))[0]
            if kind == 3:
                raise ValueError(f"{path}: PT_INTERP found; standalone drop requires static linking")
    dynamic = subprocess.check_output(["readelf", "-d", str(path)], text=True)
    if "(NEEDED)" in dynamic:
        raise ValueError(f"{path}: DT_NEEDED found in standalone drop")

def verify_revision(binary, revision, directory, runtime_test):
    out = directory / "identity"
    subprocess.run([str(runtime_test), "--", "qemu-x86_64", "-cpu",
                    "max,-avx2,-fma,-fma4,-bmi2,-avx512f", str(binary),
                    "identity", "--dry-run", "--out", str(out)], check=True,
                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    record = json.loads((out / "run.json").read_text())
    if record["artifacts"]["engine_commit"] != revision:
        raise ValueError("binary engine_commit does not match source revision")
    if record["artifacts"]["runtime_sha256"] != sha(binary):
        raise ValueError("binary runtime hash does not match executed artifact")
    if record.get("passed_gate") or record.get("provenance") != "mock":
        raise ValueError("release identity verification must remain mock evidence")
    return record

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--prefix", type=Path, required=True)
    p.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[1])
    p.add_argument("--revision", required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--runtime-test", type=Path,
                   default=Path.home() / ".local/bin/runtime-test")
    a = p.parse_args()
    revision = subprocess.check_output(["git", "-C", str(a.source), "rev-parse", a.revision + "^{commit}"], text=True).strip()
    epoch = int(subprocess.check_output(["git", "-C", str(a.source), "show", "-s", "--format=%ct", revision], text=True))
    with tempfile.TemporaryDirectory(prefix="bonaire-drop-") as temporary:
        root = Path(temporary) / "bonaire"
        shutil.copytree(a.prefix, root, symlinks=False)
        # Nix output directories are read-only. The staging copy must accept
        # its source archive and receipts without altering the store output.
        for directory in [root, *(p for p in root.rglob("*") if p.is_dir())]:
            directory.chmod(stat.S_IMODE(directory.stat().st_mode) | stat.S_IWUSR)
        for name in ("bonaire-diag", "bonaire-governor"):
            require_static(root / "bin" / name)
        identity = verify_revision(root / "bin/bonaire-diag", revision,
                                   Path(temporary), a.runtime_test)
        (root / "lab-identity.json").write_text(json.dumps(identity, indent=2) + "\n")
        source_tar = root / "source.tar"
        with source_tar.open("wb") as f:
            subprocess.run(["git", "-C", str(a.source), "archive", "--format=tar", revision], stdout=f, check=True)
        (root / "drop.json").write_text(json.dumps(dict(
            schema_version=1, engine_commit=revision, target="PS4-Jaguar-gfx704",
            provenance="lab-build", ready_for_c1=False,
            qualification="No console gates have passed. Follow the supplied run cards and STATUS.md.",
            distribution="static host tools; offline source; no weights",
        ), indent=2) + "\n")
        sums = []
        for path in sorted(root.rglob("*")):
            if path.is_file():
                sums.append(sha(path) + "  " + path.relative_to(root).as_posix())
        (root / "SHA256SUMS").write_text("\n".join(sums) + "\n")
        a.out.parent.mkdir(parents=True, exist_ok=True)
        if a.out.exists():
            raise ValueError("refusing to overwrite an existing drop")
        plain = Path(temporary) / "drop.tar"
        with tarfile.open(plain, "w") as archive:
            for path in sorted(root.rglob("*")):
                info = archive.gettarinfo(str(path), "bonaire/" + path.relative_to(root).as_posix())
                info.uid = info.gid = 0
                info.uname = info.gname = ""
                info.mtime = epoch
                if path.is_file():
                    with path.open("rb") as f:
                        archive.addfile(info, f)
                else:
                    archive.addfile(info)
        subprocess.run(["zstd", "-q", "-19", "--no-progress", str(plain), "-o", str(a.out)], check=True)
        print(json.dumps(dict(path=str(a.out), sha256=sha(a.out), bytes=a.out.stat().st_size, engine_commit=revision, ready_for_c1=False)))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
