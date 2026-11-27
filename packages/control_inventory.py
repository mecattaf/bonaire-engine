#!/usr/bin/env python3
"""Read the Garlic PMQ5 index without opening/requantizing control weights."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

HEADER=struct.Struct('<4s10I2f128sQI8I')
TENSOR=struct.Struct('<QQIIQI')
INDEX_SHA256='a941bdaf4d031af36f8010aa5e56ab9f9991785401c64519f2f53f5d2d880295'


def inventory(data):
    if hashlib.sha256(data).hexdigest()!=INDEX_SHA256:
        raise ValueError('control model.idx differs from frozen pin')
    if len(data)<HEADER.size:raise ValueError('truncated PMQ5 index')
    x=HEADER.unpack_from(data)
    if x[0]!=b'PMQ5' or len(data)!=HEADER.size+x[15]*TENSOR.size:
        raise ValueError('invalid PMQ5 header/length')
    n,h,f,q,kv,hd,vocab,cap,eos,eos2=x[1:11]
    eps,theta,path,gpu_bytes,count=x[11:16]
    kh,vh,kdim,vdim,rope_dim,mask,im_start,flags=x[16:]
    if n!=32 or mask!=0x88888888:raise ValueError('control layer schedule changed')
    names=['embed','final_norm']
    layers=[]
    for i in range(n):
        full=bool(mask&(1<<i))
        layers.append('attention' if full else 'deltanet')
        mixer=('q_norm','k_norm','wqkv','wo') if full else ('w_in','conv','A','dt_bias','gnorm','wout')
        names.extend(f'{i}.{role}' for role in ('attn_norm','mlp_norm',*mixer,'wgu','wdown'))
    if flags&1:names.append('lm_head')
    if flags&4:names.append('vocab_ids')
    if len(names)!=count:raise ValueError('control tensor count disagrees with schedule')
    codecs={0:'F32',1:'garlic-Q8',2:'garlic-Q4',3:'garlic-Q4-interleaved',4:'garlic-Q4-row',5:'garlic-Q3-interleaved',
            6:'garlic-Q4-SWAR',7:'U32-token-ids',8:'garlic-Q3-SWAR'}
    tensors=[]
    for i,name in enumerate(names):
        offset,size,rows,cols,scales,typ=TENSOR.unpack_from(data,HEADER.size+i*TENSOR.size)
        if typ not in codecs:raise ValueError('unsupported control tensor format')
        tensors.append(dict(name=name,offset=offset,bytes=size,rows=rows,columns=cols,
                            scales_offset=scales,codec=codecs[typ]))
    return dict(schema_version=1,format='PMQ5',index_sha256=INDEX_SHA256,tensor_count=count,
                source_pin='e8263d9cea086297d826092b668d5c86a89a793a',
                source='Garlic chat/assets_9b/model.idx',
                published_weight_file_bytes=4641752088,whole_weight_digest_verified=False,
                gpu_weight_bytes=gpu_bytes,weight_path=path.split(b'\0')[0].decode(),
                tensors=tensors,descriptor=dict(schema_version=1,package='garlic-qwen35-9b-control',family='qwen35',
                control_only=True,status='harvested',evidence_location='lab-cpu-index',
                trunk_layers=n,layer_types=layers,full_attention_mask=f'0x{mask:016x}',
                hidden_size=h,intermediate_size=f,query_heads=q,kv_heads=kv,head_dim=hd,gqa_ratio=q//kv,
                vocab_size=vocab,head_rows=(vocab+255)//256*256,context_cap=cap,
                vocab_map=bool(flags&4),head_tensor_index=count-1-bool(flags&4),
                linear_key_heads=kh,linear_value_heads=vh,linear_key_dim=kdim,linear_value_dim=vdim,
                rope_dims=rope_dim,rope_theta=theta,rms_epsilon=eps,
                kv_codec='garlic-TQ4',activation_dtype='garlic-I8-SWAR',
                mtp_enabled=False,submission_token_cap=10,flags=flags,
                eos=eos,eos2=eos2,im_start=im_start))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('index',type=Path)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--descriptor',type=Path)
    a=p.parse_args()
    out=inventory(a.index.read_bytes())
    a.output.write_text(json.dumps(out,indent=2)+'\n')
    if a.descriptor:a.descriptor.write_text(json.dumps(out['descriptor'],indent=2)+'\n')
    print(json.dumps(dict(tensor_count=out['tensor_count'],index_sha256=out['index_sha256'])))


if __name__=='__main__':main()
