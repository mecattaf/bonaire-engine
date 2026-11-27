#!/usr/bin/env python3
"""Same-source gfx1151/wave64 correctness build, never a console package."""
import argparse
import json
import os
from pathlib import Path
import struct
import subprocess
import re
import sys

from compile_bundle import CLANG,FLAGS,assembly_metadata
from pkrn import Elf,sha256

LLD='/nix/store/9pgmi9qi71x3wjj3j2lhdv2dcwrkvizd-lld-22.0.0-rocm/bin/ld.lld'


def resolve_tool(explicit, variable, historical):
    selected = explicit if explicit is not None else os.environ.get(variable, historical)
    path = Path(selected).expanduser()
    if not path.is_file():
        raise ValueError(f'{variable} tool is missing: {path}; enter the pinned gpuLab shell or provide its explicit path')
    # lld selects its driver from argv[0]; preserve an ld.lld symlink name.
    return str(path.absolute())


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--clang')
    p.add_argument('--lld')
    p.add_argument('--define',action='append',default=[])
    a=p.parse_args()
    a.clang=resolve_tool(a.clang,'BONAIRE_KERNEL_COMPILER',CLANG)
    a.lld=resolve_tool(a.lld,'BONAIRE_LAB_LINKER',LLD)
    version=subprocess.run([a.clang,'--version'],capture_output=True,text=True,check=True).stdout
    if not version.startswith('clang version 21.1.8\n'):raise ValueError('pinned clang21.1.8 required')
    linker_version=subprocess.run([a.lld,'--version'],capture_output=True,text=True,check=True).stdout
    if not re.match(r'LLD 22\.0\.0(?:-rocm)?(?:\s|$)',linker_version):
        raise ValueError('pinned LLD22.0.0-rocm lab linker required')
    a.out.mkdir(parents=True,exist_ok=True)
    # The deployment-only buffer addr64/DS restrictions are not portable
    # RDNA instruction restrictions. Algorithm source and arithmetic policy
    # stay identical; the target's HSA descriptors are generated afresh.
    flags=FLAGS[:FLAGS.index('-Xclang')]
    flags[flags.index('-mcpu=bonaire')]='-mcpu=gfx1151'
    flags+=['-mwavefrontsize64']
    for definition in a.define:
        if not re.fullmatch(r'[A-Z][A-Z0-9_]*',definition):raise ValueError('invalid lab feature define')
        flags+=['-D'+definition]
    commands=[]
    for mode,name in [('-S','kernels.s'),('-c','kernels.o')]:
        command=[a.clang,*flags,mode,str(a.source.resolve()),'-o',str((a.out/name).resolve())]
        commands.append(command)
        result=subprocess.run(command,capture_output=True,text=True)
        (a.out/(name+'.log')).write_text(result.stdout+result.stderr)
        if result.returncode:raise ValueError('lab source compile failed: inspect log')
    # HIP supplies scratch from the target HSA descriptor. Native export still
    # forbids every scratch byte; RDNA resource differences are recorded here.
    metadata=assembly_metadata((a.out/'kernels.s').read_text(),reject_spills=False)
    elf=Elf((a.out/'kernels.o').read_bytes())
    for name,rec in metadata.items():
        sec,offset,_,_=elf.symbols[name+'.kd']
        rec['kernarg_size']=struct.unpack_from('<I',elf.section_data(sec),offset+8)[0]
        rec['scratch_bytes']=struct.unpack_from('<I',elf.section_data(sec),offset+4)[0]
    command=[a.lld,'-shared',str((a.out/'kernels.o').resolve()),'-o',str((a.out/'kernels.hsaco').resolve())]
    commands.append(command)
    subprocess.run(command,check=True,capture_output=True,text=True)
    manifest=dict(schema_version=1,target='gfx1151',wavefront_size=64,
                  purpose='same-source correctness only',source_sha256=sha256(a.source.read_bytes()),
                  feature_defines=a.define,
                  module_sha256=sha256((a.out/'kernels.hsaco').read_bytes()),
                  compiler=dict(version=version.splitlines()[0],executable=a.clang,
                                sha256=sha256(Path(a.clang).read_bytes())),
                  linker=dict(executable=a.lld,sha256=sha256(Path(a.lld).read_bytes()),version=linker_version.splitlines()[0]),
                  commands=commands,kernels=metadata)
    (a.out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps(dict(target='gfx1151',wavefront_size=64,kernels=list(metadata),module_sha256=manifest['module_sha256'])))


if __name__=='__main__':
    try:
        main()
    except (ValueError,OSError,subprocess.CalledProcessError) as exc:
        print('compile_lab: '+str(exc),file=sys.stderr)
        raise SystemExit(20)
