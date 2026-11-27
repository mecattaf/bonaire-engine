#!/usr/bin/env python3
"""Source/assembly-only diagnostic audit; this does not pass console gates."""
import argparse
import json
from pathlib import Path
import re

from pkrn import Bundle,verify_manifest,audit_assembly,sha256


def audit(directory):
    manifest=json.loads((directory/'manifest.json').read_text())
    bundle=Bundle.parse((directory/'kernels.bin').read_bytes())
    verify_manifest(bundle,manifest)
    assembly=(directory/'bonaire.s').read_text()
    audit_assembly(assembly)
    match=re.search(r'^clock_chain:.*?^\.Lfunc_end\d+:',assembly,re.M|re.S)
    if not match:raise ValueError('clock function assembly bounds missing')
    body=match.group()
    adds=re.findall(r'^\s*v_add_f32\s+(v\d+),\s*(v\d+),\s*1\.0\s*$',body,re.M)
    memtimes=len(re.findall(r'^\s*s_memtime\b',body,re.M))
    backedges=re.findall(r'^\s*s_cbranch_scc1\s+(\.LBB\d+_\d+)',body,re.M)
    if len(adds)!=64 or not all(dst==src==adds[0][0] for dst,src in adds) or memtimes!=2:
        raise ValueError('clock chain was reassociated, shortened or untimed')
    return dict(schema_version=1,evidence_location='lab-static',status='builds',
                bundle_sha256=sha256(bundle.encode()),source_sha256=sha256((directory/'diag.cl').read_bytes()),
                assembly_sha256=sha256(assembly.encode()),
                clock_chain=dict(dependent_adds_per_loop=64,one_dependent_vector_register=True,s_memtime_count=2,
                                 console_calibration='pending',cycle_latency_is_hardware_assumption=True),
                checksum=dict(algorithm='mix-sum32-xor32-v1',required_groups=64,required_local_dims=[256,1,1],
                              output_bytes=512,tail_guard=True,console_correctness='pending'),
                coherence=dict(algorithm='data[i] XOR (salt+i*0x9e3779b9) modulo 2^32',
                               local_dims=[256,1,1],tail_guard=True,console_correctness='pending'))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    result=audit(a.directory)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


if __name__=='__main__':main()
