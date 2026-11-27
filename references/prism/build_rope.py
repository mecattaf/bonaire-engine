#!/usr/bin/env python3
"""Build and record the pinned Prism text RoPE oracle on Strix."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import socket
import subprocess


def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if socket.gethostname()!='strix-coordinator':p.exit(30,'Strix only\n')
    source=Path(__file__).with_name('rope_oracle.c');cc=Path(shutil.which('cc')).resolve()
    flags=['-O2','-fPIC','-shared','-ffp-contract=off','-fno-fast-math']
    command=[str(cc),*flags,str(source.resolve()),'-lm','-o',str(a.output.resolve())]
    subprocess.run(command,check=True)
    # ldd identifies the actual runtime libm used by the calls preserved above.
    dependencies=subprocess.check_output(['ldd',str(a.output.resolve())],text=True)
    libm=[Path(line.split('=>',1)[1].split()[0]) for line in dependencies.splitlines() if 'libm.so' in line and '=>' in line]
    if len(libm)!=1:raise ValueError('exactly one runtime libm required')
    result=dict(schema_version=1,source_sha256=digest(source),module_sha256=digest(a.output),
                compiler=dict(executable=str(cc),sha256=digest(cc),version=subprocess.check_output([str(cc),'--version'],text=True).splitlines()[0]),
                libm=dict(path=str(libm[0]),sha256=digest(libm[0])),command=command,
                specialization=dict(n_dims=64,freq_base=10000000,freq_scale=1,ext_factor=0,mscale=1,
                                    text_positions='equal T/H/W/E',freq_factors=None))
    a.output.with_suffix('.build.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))


if __name__=='__main__':main()
