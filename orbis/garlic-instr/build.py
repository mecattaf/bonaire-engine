#!/usr/bin/env python3
"""Apply the pinned instrumentation patch and build Garlic Server, without upload.

Run on Strix. The SDK input is OpenOrbis v0.5.4 release toolchain-llvm-18;
its immutable archive receipt is recorded separately. Clang and LLD are explicit
paths, substituted for Zig's clang/lld subcommands without changing donor flags.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import shlex
import shutil
import subprocess
import tempfile
import struct
import uuid

PIN = "0dbdb782c57c2e686d8e2320cbd1dc78231a48ee"
KERNEL_SHA = "5e06cd28a07f37ed858bf77c9e1feee079a5d5cf8f953f93c053a62cee8e20fa"

def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1048576), b""): h.update(block)
    return h.hexdigest()

def command(*args, **kw): return subprocess.run(list(map(str, args)), check=True, **kw)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", required=True, type=Path)
    p.add_argument("--toolchain", required=True, type=Path)
    p.add_argument("--clang", required=True, type=Path)
    p.add_argument("--lld", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--keep-build", action="store_true")
    p.add_argument("--series", default="series", choices=("series", "series-clocks"))
    p.add_argument("--runtime-library-dir", type=Path, action="append", default=[])
    a = p.parse_args()
    source, toolchain = a.source.resolve(), a.toolchain.resolve()
    clang, lld, out = a.clang.resolve(), a.lld.resolve(), a.out.resolve()
    patch_root = Path(__file__).parent
    series = [line.strip() for line in (patch_root / a.series).read_text().splitlines() if line.strip() and not line.startswith("#")]
    patches = [patch_root / name for name in series]
    patch = patches[0]
    patch_entries = [{"file": name, "sha256": sha(path)} for name,path in zip(series,patches)]
    patchset_sha = hashlib.sha256(json.dumps(patch_entries,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    for binary in (clang, lld):
        if not binary.is_file(): p.error("missing explicit compiler/linker: " + str(binary))
    if subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip() != PIN:
        p.error("source is not pinned Garlic fork")
    if sha(source / "chat/assets_9b/kernels.bin") != KERNEL_SHA: p.error("control bundle hash mismatch")
    work = Path(tempfile.mkdtemp(prefix="bonaire-orbis-build-", dir="/tmp"))
    out.mkdir(parents=True, exist_ok=True)
    receipt = {"schema_version": 1, "donor_revision": PIN, "patch_sha256": sha(patch),
               "patches": patch_entries, "patchset_sha256": patchset_sha,
               "kernels_sha256": KERNEL_SHA, "compiler": str(clang), "compiler_sha256": sha(clang),
               "compiler_version": subprocess.check_output([str(clang), "--version"], text=True).splitlines()[0],
               "linker": str(lld), "linker_sha256": sha(lld), "flags": "donor build.py CFLAGS unchanged",
               "upload": False, "console_qualified": False, "state": "incomplete"}
    loader_alias = None
    try:
        checkout = work / "garlic"
        command("git", "clone", "--no-hardlinks", "--no-checkout", source, checkout)
        command("git", "-C", checkout, "checkout", "--detach", PIN)
        for current_patch in patches:
            command("git", "-C", checkout, "apply", "--check", current_patch)
            command("git", "-C", checkout, "apply", current_patch)
        if sha(checkout / "chat/assets_9b/kernels.bin") != KERNEL_SHA: p.error("patch changed kernel bytes")
        sdk = work / "toolchain"
        shutil.copytree(toolchain / "OpenOrbis", sdk / "OpenOrbis", symlinks=True)
        (sdk / "zig").mkdir()
        shim = sdk / "zig/zig"
        shim.write_text("#!/bin/sh\nset -eu\nkind=$1\nshift\ncase $kind in\nclang) exec " + shlex.quote(str(clang)) +
                        " \"$@\";;\nld.lld) exec " + shlex.quote(str(lld)) + " \"$@\";;\n*) exit 30;;\nesac\n")
        shim.chmod(0o755)
        # OpenOrbis' self-contained .NET PkgTool assumes an FHS interpreter.
        # Patch this disposable SDK copy, preserving the downloaded SDK input.
        cc = shutil.which("cc")
        if not cc: p.error("host C compiler required to locate Nix runtime libraries")
        def libpath(name):
            return Path(subprocess.check_output([cc, "-print-file-name=" + name], text=True).strip()).resolve()
        libc = libpath("libc.so.6")
        interpreter = libc.parent / "ld-linux-x86-64.so.2"
        rpath = ":".join(dict.fromkeys(str(libpath(name).parent) for name in ("libc.so.6", "libstdc++.so.6", "libgcc_s.so.1")))
        rpath += "".join(":" + str(path.resolve()) for path in a.runtime_library_dir)
        receipt["pkgtool_library_path"] = rpath
        pkgtool = sdk / "OpenOrbis/PS4Toolchain/bin/linux/PkgTool.Core"
        # A .NET single-file host embeds absolute file offsets. Ordinary patchelf
        # moves its appended bundle, corrupting those offsets. Replace PT_INTERP
        # in place with a short private loader symlink; all file offsets stay exact.
        loader_alias = Path("/tmp/bgi-" + uuid.uuid4().hex[:12] + ".ld")
        loader_alias.symlink_to(interpreter)
        image = bytearray(pkgtool.read_bytes())
        if image[:6] != b"\x7fELF\x02\x01": raise RuntimeError("expected little-endian ELF64 PkgTool")
        phoff = struct.unpack_from("<Q",image,32)[0]
        phentsize, phnum = struct.unpack_from("<HH",image,54)
        for i in range(phnum):
            at=phoff+i*phentsize
            if struct.unpack_from("<I",image,at)[0] != 3: continue
            offset=struct.unpack_from("<Q",image,at+8)[0]
            size=struct.unpack_from("<Q",image,at+32)[0]
            replacement=os.fsencode(loader_alias)+b"\0"
            if len(replacement)>size: raise RuntimeError("loader alias does not fit original PT_INTERP")
            image[offset:offset+size]=replacement+b"\0"*(size-len(replacement))
            break
        else: raise RuntimeError("PkgTool has no PT_INTERP")
        pkgtool.write_bytes(image)
        bundle = pkgtool.with_name("PkgTool.Core.bundle")
        pkgtool.rename(bundle)
        pkgtool.write_text("#!/bin/sh\nexport LD_LIBRARY_PATH=" + shlex.quote(rpath) + "\nexec " + shlex.quote(str(bundle)) + " \"$@\"\n")
        pkgtool.chmod(0o755)
        env = dict(os.environ, GARLIC_TOOLCHAIN=str(sdk), DOTNET_BUNDLE_EXTRACT_BASE_DIR=str(work / "dotnet-cache"))
        env.pop("PS4_IP", None); env.pop("PS4_FTP_PORT", None)
        with (out / "build.log").open("w") as log:
            command("python3", "build_chat.py", "--server", cwd=checkout, env=env, stdout=log, stderr=subprocess.STDOUT)
        packages = list((checkout / "build/chat").glob("*.pkg"))
        if len(packages) != 1: raise RuntimeError("expected one built fPKG")
        package = out / "garlic-server-instr.pkg"
        shutil.copy2(packages[0], package)
        receipt.update(state="builds", package_sha256=sha(package), package_bytes=package.stat().st_size,
                       packaged_kernels_sha256=sha(checkout / "build/chat/pkg/assets/kernels.bin"))
        if receipt["packaged_kernels_sha256"] != KERNEL_SHA: raise RuntimeError("packaged kernel hash differs")
        print(package)
    except Exception as exc:
        receipt.update(state="build-failed", error=str(exc))
        raise
    finally:
        if loader_alias is not None and loader_alias.is_symlink(): loader_alias.unlink()
        (out / "build-receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
        if a.keep_build: print("Build checkout:", work)
        else: shutil.rmtree(work)

if __name__ == "__main__": main()
