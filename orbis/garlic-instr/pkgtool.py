#!/usr/bin/env python3
"""Run the pinned SDK's bundled PkgTool on Nix, in a disposable host directory.

The original SDK binary is copied, and its ELF interpreter is replaced in place
without moving .NET bundle offsets. No SDK input is modified. Pass OpenSSL1.1
as --runtime-library-dir; this is an offline build/extraction helper.
"""
from pathlib import Path
import argparse
import os
import shutil
import struct
import subprocess
import tempfile
import uuid

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--binary",type=Path,required=True)
    p.add_argument("--runtime-library-dir",type=Path,action="append",default=[])
    p.add_argument("arguments",nargs=argparse.REMAINDER)
    a=p.parse_args()
    args=a.arguments[1:] if a.arguments[:1]==["--"] else a.arguments
    if not args:p.error("PkgTool command required after --")
    cc=shutil.which("cc")
    if not cc:p.error("host C compiler required to resolve Nix runtime libraries")
    def lib(name):return Path(subprocess.check_output([cc,"-print-file-name="+name],text=True).strip()).resolve()
    dirs=list(dict.fromkeys(str(lib(n).parent) for n in ("libc.so.6","libstdc++.so.6","libgcc_s.so.1")))
    dirs.extend(str(d.resolve()) for d in a.runtime_library_dir)
    loader=lib("libc.so.6").parent/"ld-linux-x86-64.so.2"
    alias=Path("/tmp/bgi-"+uuid.uuid4().hex[:12]+".ld")
    with tempfile.TemporaryDirectory(prefix="bonaire-pkgtool-",dir="/tmp") as temp:
        executable=Path(temp)/"PkgTool.Core"
        shutil.copy2(a.binary,executable)
        try:
            alias.symlink_to(loader)
            image=bytearray(executable.read_bytes())
            if image[:6]!=b"\x7fELF\x02\x01":raise RuntimeError("expected little-endian ELF64")
            phoff=struct.unpack_from("<Q",image,32)[0];ents,num=struct.unpack_from("<HH",image,54)
            for i in range(num):
                at=phoff+i*ents
                if struct.unpack_from("<I",image,at)[0]!=3:continue
                off=struct.unpack_from("<Q",image,at+8)[0];size=struct.unpack_from("<Q",image,at+32)[0]
                value=os.fsencode(alias)+b"\0"
                if len(value)>size:raise RuntimeError("loader alias too long")
                image[off:off+size]=value+b"\0"*(size-len(value))
                break
            else:raise RuntimeError("missing PT_INTERP")
            executable.write_bytes(image)
            env=dict(os.environ,LD_LIBRARY_PATH=":".join(dirs),DOTNET_SYSTEM_GLOBALIZATION_INVARIANT="1",
                     DOTNET_BUNDLE_EXTRACT_BASE_DIR=str(Path(temp)/"dotnet-cache"))
            return subprocess.run([str(executable),*args],env=env).returncode
        finally:
            if alias.is_symlink():alias.unlink()

if __name__=="__main__":raise SystemExit(main())
