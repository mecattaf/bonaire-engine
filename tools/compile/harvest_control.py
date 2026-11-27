#!/usr/bin/env python3
"""Manifest the unchanged control; retain a separately rejected rebuild report."""
import argparse
import json
from pathlib import Path
import struct

from compile_bundle import assembly_metadata, rebuild_report, interface_for, costs
from pkrn import Bundle, Elf, CONTROL_SHA256, sha256


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bundle',type=Path,required=True)
    p.add_argument('--assembly',type=Path,required=True)
    p.add_argument('--object',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--evidence',type=Path,required=True)
    a=p.parse_args()
    raw=a.bundle.read_bytes()
    if sha256(raw)!=CONTROL_SHA256:
        p.exit(20,'control identity mismatch\n')
    b=Bundle.parse(raw)
    assembly=a.assembly.read_text()
    elf=Elf(a.object.read_bytes())
    metadata=assembly_metadata(assembly,reject_spills=False)
    report=rebuild_report(elf,assembly,b)
    a.evidence.mkdir(parents=True,exist_ok=True)
    (a.evidence/'rebuild-report.json').write_text(json.dumps(report,indent=2)+'\n')
    (a.evidence/'cost.json').write_text(json.dumps(costs(assembly),indent=2)+'\n')
    schemas={}
    for k in b.kernels:
        if k.name not in metadata:
            raise ValueError('rebuilt source lacks canonical symbol')
        fields=metadata[k.name]
        sec,offset,_,_=elf.symbols[k.name+'.kd']
        kd=elf.section_data(sec)[offset:offset+64]
        fields.update(kernarg_size=struct.unpack_from('<I',kd,8)[0],
                      interface=interface_for(k.name),status='harvested',
                      schema_provenance='unchanged-source metadata, pinned clang21.1.8 rebuild')
        # Register counts in the rebuild are not the canonical binary's
        # resource declarations; keep those only in the rejected report.
        fields.pop('sgpr_count',None)
        fields.pop('vgpr_count',None)
        schemas[k.name]=fields
    m=b.manifest(compiler=dict(identity='upstream checked-in binary',
                              executable_sha256=None,version=None),descriptors=schemas)
    m['source_pin']='e8263d9cea086297d826092b668d5c86a89a793a'
    m['source_repo']='https://github.com/leonardo-alegria/garlic-llm'
    m['rebuild_status']=report['status']
    m['rebuild_replaces_canonical']=False
    a.output.write_text(json.dumps(m,indent=2)+'\n')
    print(json.dumps(dict(kernel_count=len(b.kernels),text_bytes=len(b.text),
                          canonical_sha256=sha256(raw),rebuild_status=report['status'],
                          scratch_kernels=[k['name'] for k in report['scratch_kernels']])))


if __name__=='__main__':main()
