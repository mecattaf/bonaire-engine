#!/usr/bin/env python3
"""Explicit Strix-only model staging. No boot/service-start downloads.

Downloaded bytes never enter the repository. Expected SHA-256 comes from the
pinned HF LFS object, and is checked before the staging name is published.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import socket
import urllib.request

MODELS = {
    'bonsai-2b-ptq': ('prism-ml/Ternary-Bonsai-2-2B-gguf', 'a6032a5089ac27e96be3a80c7b42d1ad0bd89887',
                      'Ternary-Bonsai-2-2B-PTQ1_0.gguf', 429183456,
                      '36061ad406df8a4903a6db005be350c50fabfaf717f9ef0acf4b76adcd9929fa'),
    'bonsai-2b-pq2': ('prism-ml/Ternary-Bonsai-2-2B-gguf', 'a6032a5089ac27e96be3a80c7b42d1ad0bd89887',
                      'Ternary-Bonsai-2-2B-PQ2_0.gguf', 517312992,
                      'd5f01a4ecaf49239653308ee732ad1a0c5f802c0ddb997549fc7b694c8b45928'),
    'qwen3-06b-q8': ('Qwen/Qwen3-0.6B-GGUF', '23749fefcc72300e3a2ad315e1317431b06b590a',
                     'Qwen3-0.6B-Q8_0.gguf', 639446688,
                     '9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031'),
    'maple-preview-tq1': ('deepgrove/maple-preview-GGUF', 'f5466f918e0c50cdb9d4d47a6f35813509a42a30',
                           'maple-preview-TQ1_0-head-Q4_K.gguf', 4984016416,
                           '54016e4d543bd688829e67103fc85b8396db94b7f8eb3f81fa95884e44393872'),
    'ornith-9b-q4km': ('ornith-ai/Ornith-1.5-9B-GGUF', 'abdd624b12ebf020b767fff532ff44fe552b28c3',
                      'Ornith-1.5-9B-Q4_K_M.gguf', 5780090816,
                      '70c112196e0b7023803c9762752e46d29e612a92c83f995bc3ba1ceb07e8fab6'),
    'bonsai-9b-ptq': ('prism-ml/Ternary-Bonsai-2-9B-gguf', '82265ccc78ddaac4700286a35e9badcc32376dd9',
                      'Ternary-Bonsai-2-9B-PTQ1_0.gguf', 1997486976,
                      '3561df7ac7d26a71ffa991ac2db740b10841c3a350aa2676ccd3ff5d428b4e8b'),
    'bonsai-9b-pq2': ('prism-ml/Ternary-Bonsai-2-9B-gguf', '82265ccc78ddaac4700286a35e9badcc32376dd9',
                      'Ternary-Bonsai-2-9B-PQ2_0.gguf', 2416851840,
                      '7a89ab48f5038c704480f60781f9b8d4035351f5f6beb7d11fad80001fde23f9'),
    'bonsai-27b-ptq': ('prism-ml/Ternary-Bonsai-2.5-27B-GGUF', '28a7093cc25bc151cc2b284c5570f12ce343fdcf',
                       'Ternary-Bonsai-2.5-27B-PTQ1_0.gguf', 5993834848,
                       '929560ec9d37cf3cadd4b00cc87b51c570082a628dd830b4692dc0b2ed18dbbe'),
    'bonsai-27b-pq2': ('prism-ml/Ternary-Bonsai-2.5-27B-GGUF', '28a7093cc25bc151cc2b284c5570f12ce343fdcf',
                       'Ternary-Bonsai-2.5-27B-PQ2_0.gguf', 7253354848,
                       '103a11c94324029d8bae3f8152f30bba414730064cfb77438f8589db72e1aa85')}


def digest_file(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        while data:=f.read(8<<20):h.update(data)
    return h.hexdigest()


def download(key, destination):
    if socket.gethostname()!='strix-coordinator':
        raise ValueError('full model staging is restricted to strix-coordinator')
    repo,revision,name,size,digest=MODELS[key]
    destination.mkdir(parents=True,exist_ok=True)
    target=destination/name
    if target.exists() and target.stat().st_size==size and digest_file(target)==digest:
        return dict(key=key,sha256=digest,bytes=size,verified=True,reused=True)
    url=f'https://huggingface.co/{repo}/resolve/{revision}/{name}?download=true&bonaire_full=1'
    h=hashlib.sha256()
    partial=target.with_suffix('.gguf.partial')
    got=0
    with urllib.request.urlopen(url,timeout=60) as response,partial.open('wb') as output:
        if response.status!=200:
            raise ValueError('full download returned a partial response')
        while chunk:=response.read(8<<20):
            got+=len(chunk)
            if got>size:raise ValueError('download exceeds pinned byte count')
            h.update(chunk)
            output.write(chunk)
        output.flush()
        os.fsync(output.fileno())
    if got!=size or h.hexdigest()!=digest:
        raise ValueError(f'{key}: downloaded identity differs from frozen pin')
    os.replace(partial,target)
    receipt=dict(key=key,sha256=digest,bytes=size,verified=True,reused=False)
    (destination/(key+'.json')).write_text(json.dumps(receipt,indent=2)+'\n')
    return receipt


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('models',nargs='+',choices=sorted(MODELS))
    p.add_argument('--destination',type=Path,default=Path('/tmp/bonaire-models'))
    a=p.parse_args()
    for key in a.models:
        print(json.dumps(download(key,a.destination)),flush=True)


if __name__=='__main__':main()
