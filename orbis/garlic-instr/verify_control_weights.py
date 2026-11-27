#!/usr/bin/env python3
"""Verify the published Garlic 1.19 control bytes against the pinned donor index.

Run on Strix after PkgTool extraction. This never requantizes or loads a model.
Any mismatch stops the weight gate; the operator must pull installed bytes under
the handoff's D4 fallback instead of choosing another file silently.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct

PKG_BYTES=5662572544
PKG_SHA="6a774c8532d6b1c1ea08bfde0fa91ea83e12643e24776a80b057df40e94ebc69"
WEIGHT_BYTES=4641752088
INDEX_SHA="a941bdaf4d031af36f8010aa5e56ab9f9991785401c64519f2f53f5d2d880295"
REC=struct.Struct("<QQIIQI")

def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1048576),b""):h.update(block)
    return h.hexdigest()

def find(root,name):
    files=[p for p in root.rglob(name) if p.is_file()]
    if len(files)!=1:raise ValueError("expected one extracted "+name)
    return files[0]

def parse_index(path):
    raw=path.read_bytes()
    if len(raw)<224 or raw[:4]!=b"PMQ5":raise ValueError("not a complete Qwen3.5 index")
    count=struct.unpack_from("<I",raw,188)[0]
    if len(raw)!=224+count*REC.size:raise ValueError("index record count/length differs")
    return [REC.unpack_from(raw,224+i*REC.size) for i in range(count)]

def check_extents(records,file_bytes):
    extents=[]
    for i,(offset,size,rows,cols,scales,fmt) in enumerate(records):
        if size==0 or offset+size>file_bytes or scales>size or fmt>8:
            raise ValueError("invalid tensor extent/format at record %d"%i)
        extents.append((offset,offset+size,i))
    extents.sort()
    for a,b in zip(extents,extents[1:]):
        if a[1]>b[0]:raise ValueError("overlapping tensor records %d/%d"%(a[2],b[2]))
    if extents[-1][1]!=file_bytes:raise ValueError("final tensor does not end at full weight file size")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--package",type=Path,required=True)
    p.add_argument("--extracted",type=Path,required=True)
    p.add_argument("--donor",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    if a.package.stat().st_size!=PKG_BYTES or sha(a.package)!=PKG_SHA:raise ValueError("source package identity differs")
    index=a.donor/"chat/assets_9b/model.idx"
    if sha(index)!=INDEX_SHA:raise ValueError("donor index identity differs")
    weights=find(a.extracted,"qwen3.5-9b-q4s.bin")
    mtp=find(a.extracted,"qwen3.5-9b-mtp.bin")
    if weights.stat().st_size!=WEIGHT_BYTES:raise ValueError("q4s file size differs from handoff gate")
    records=parse_index(index);check_extents(records,WEIGHT_BYTES)
    package_index=find(a.extracted,"model.idx")
    if parse_index(package_index)!=records:raise ValueError("published package tensor table differs from pinned donor")
    mtp_index=a.donor/"chat/assets_9b/mtp.idx"
    raw=mtp_index.read_bytes()
    if len(raw)<156 or raw[:4]!=b"PMTP":raise ValueError("invalid MTP index")
    wsize,tsize,count=struct.unpack_from("<QQI",raw,136)
    if len(raw)!=156+count*REC.size or mtp.stat().st_size!=wsize+tsize:raise ValueError("MTP file/index size differs")
    for i in range(count):
        off,size,*_=REC.unpack_from(raw,156+i*REC.size)
        if not size or off+size>wsize:raise ValueError("MTP tensor extent outside model region")
    result={"schema_version":1,"state":"identity-verified","where":"strix-file-check",
            "console_qualified":False,"source":{"repository":"garlic-llm/garlic-llm-ps4",
                "revision":"b822be026e37053bf2000ff31a759028e650f59b","file":a.package.name,"bytes":PKG_BYTES,"sha256":PKG_SHA},
            "donor_revision":"0dbdb782c57c2e686d8e2320cbd1dc78231a48ee",
            "model_idx_sha256":INDEX_SHA,"package_model_idx_sha256":sha(package_index),"tensor_records":len(records),
            "offsets_verified":True,"weights":{"file":weights.name,"bytes":WEIGHT_BYTES,"sha256":sha(weights)},
            "mtp_idx_sha256":sha(mtp_index),"mtp_tensor_records":count,
            "mtp_weights":{"file":mtp.name,"bytes":mtp.stat().st_size,"sha256":sha(mtp)}}
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))

if __name__=="__main__":main()
