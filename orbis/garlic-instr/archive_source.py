#!/usr/bin/env python3
"""Archive exact public corresponding source, patches and rebuild instructions.

Run compression on Strix. Only tracked files from the pinned public donor and
explicit local instrumentation/diagnostic inputs enter this archive. SDK,
weights, credentials, caches and compiled app outputs are excluded.
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile

PIN='0dbdb782c57c2e686d8e2320cbd1dc78231a48ee'
DIAG_SHA='fcabd3b377c3dcdda3be23233270d5dc0b63cac4267a0181468c971459c877a5'

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1048576),b''):h.update(block)
    return h.hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--donor',type=Path,required=True);p.add_argument('--diagnostic',type=Path,required=True)
    p.add_argument('--diagnostic-bundle',type=Path,required=True);p.add_argument('--notices',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();donor=a.donor.resolve();instr=Path(__file__).parent;out=a.out.resolve()
    revision=subprocess.check_output(['git','-C',str(donor),'rev-parse','HEAD'],text=True).strip()
    if revision!=PIN:raise RuntimeError('donor HEAD differs from pin')
    subprocess.run(['git','-C',str(donor),'diff','--exit-code','HEAD'],check=True)
    if sha(a.diagnostic_bundle)!=DIAG_SHA:raise RuntimeError('diagnostic bundle differs')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='bgi-corresponding-source-',dir='/tmp') as temp:
        work=Path(temp);bundle=work/'garlic-fork.bundle'
        subprocess.run(['git','-C',str(donor),'bundle','create',str(bundle),'HEAD'],check=True)
        subprocess.run(['git','-C',str(donor),'bundle','verify',str(bundle)],check=True)
        snapshot=work/'snapshot.tar'
        with snapshot.open('wb') as f:
            subprocess.run(['git','-C',str(donor),'archive','--format=tar','--prefix=garlic-llm/',PIN],stdout=f,check=True)
        snapshot_sha=sha(snapshot)
        metadata={'schema_version':1,'donor_revision':PIN,'donor_snapshot_tar_sha256':snapshot_sha,
                  'donor_bundle_sha256':sha(bundle),'weights_included':False,'sdk_included':False,
                  'diagnostic_bundle_sha256':DIAG_SHA,'console_qualified':False,
                  'patch_series':{}}
        for series in ('series','series-clocks'):
            metadata['patch_series'][series]=[{'file':name,'sha256':sha(instr/name)} for name in
                (instr/series).read_text().splitlines() if name and not name.startswith('#')]
        readme=work/'SOURCE.txt'
        readme.write_text('Corresponding source for the instrumented Garlic Orbis packages.\n\n'
            'garlic-llm/ is the exact pristine public donor snapshot at '+PIN+'.\n'
            'garlic-fork.bundle contains its complete reachable Git objects and HEAD.\n'
            'instrumentation/series is the frozen default two-patch package.\n'
            'instrumentation/series-clocks additionally applies the optional clock patch.\n'
            'No weights, SDK, credentials, caches or app build products are included.\n\n'
            'Rebuild on Strix, using the pinned toolchain described in instrumentation/README.md:\n'
            '  git clone garlic-fork.bundle donor\n'
            '  git -C donor checkout --detach '+PIN+'\n'
            '  python3 instrumentation/build.py --source donor --toolchain TOOLCHAIN \\\n'
            '    --clang PINNED_CLANG --lld PINNED_LLD --runtime-library-dir OPENSSL11_LIB \\\n'
            '    --out OUTPUT [--series series-clocks]\n\n'
            'The builder creates a disposable clone and applies all ordered patches.\n'
            'It preserves the primary control kernel SHA and never uploads to a console.\n'
            'diagnostic/ contains the optional secondary shader source, assembly, manifest\n'
            'and exact diagnostic-kernels.bin, independently pinned in SOURCE-RECEIPT.json.\n'
            'Package hashes and validation receipts are under instrumentation/evidence/.\n'
            'No console startup, firmware compatibility, numerical parity, clock or thermal\n'
            'qualification is claimed by this source archive.\n')
        receipt=work/'SOURCE-RECEIPT.json';receipt.write_text(json.dumps(metadata,indent=2)+'\n')
        def normal(info):
            info.uid=info.gid=0;info.uname=info.gname='';return info
        with out.open('xb') as raw,gzip.GzipFile(fileobj=raw,mode='wb',mtime=0,filename='') as zipped,tarfile.open(fileobj=zipped,mode='w|') as archive:
            with tarfile.open(snapshot,'r:') as source:
                for info in source:
                    if info.isfile() and ('weights' in Path(info.name).name.lower() or Path(info.name).name.lower().endswith('.pkg')):
                        raise RuntimeError('unexpected weight/package file in donor snapshot: '+info.name)
                    archive.addfile(normal(info),source.extractfile(info) if info.isfile() else None)
            for path,name in ((bundle,'garlic-fork.bundle'),(readme,'SOURCE.txt'),(receipt,'SOURCE-RECEIPT.json')):
                archive.add(path,arcname=name,filter=normal)
            for path in sorted(instr.rglob('*')):
                relative=path.relative_to(instr)
                if not path.is_file() or '__pycache__' in relative.parts or path.suffix=='.pyc':continue
                archive.add(path,arcname=str(Path('instrumentation')/relative),filter=normal)
            for name in ('diag.cl','bonaire.s','manifest.json','cost.json'):
                archive.add(a.diagnostic/name,arcname='diagnostic/'+name,filter=normal)
            archive.add(a.diagnostic_bundle,arcname='diagnostic/diagnostic-kernels.bin',filter=normal)
            for path in sorted(a.notices.rglob('*')):
                if path.is_file():archive.add(path,arcname=str(Path('notices')/path.relative_to(a.notices)),filter=normal)
        result=dict(metadata,archive_file=out.name,archive_sha256=sha(out),archive_bytes=out.stat().st_size)
        out.with_suffix(out.suffix+'.json').write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps({'archive':str(out),'bytes':out.stat().st_size,'sha256':result['archive_sha256']}))

if __name__=='__main__':main()
