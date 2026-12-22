# SPDX-License-Identifier: GPL-3.0-only
"""Compare one saved layer-prefill CPU prediction with its own preview and time window."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

if __package__:
    from . import check
else:
    import check

SCOPE = 'attended layer prefill, unqualified'
DIRECTORY = check.NATIVE.parent / 'layer/drop'
MANIFEST = '3361b2612bc96aa9f89983bd73dd28c94d2937b5a60e13a7e5be4c74db070a45'
CASES = {**check.PREDICTIONS,
         '443': (443,25913,19378176,174,[248058,760,40,9764,2380],
                 [22.44838,14.653084,14.432283,14.320923,14.073421])}


def release(folder):
    expected = check.read(DIRECTORY/'SHA256SUMS')
    check.require(hashlib.sha256(expected).hexdigest()==MANIFEST and
                  check.read(folder/'SHA256SUMS')==expected,'wrong layer preview')
    hashes = {}
    for line in expected.decode('ascii').splitlines():
        digest,name = line.split('  ')
        check.require(check.digest(folder/name)==digest,'artifact mismatch '+name)
        hashes[name] = digest
    return hashes


def review(stage, folder, trials, intervals):
    check.status(folder,'status')
    check.require(not check.read(folder/'stderr'),'trial diagnostics')
    boot = check.read(folder/'boot_id',37).decode('ascii')
    check.require(re.fullmatch(r'[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}\n',boot),'bad boot ID')
    check.require(stage in CASES,'unknown input')
    hashes = release(trials)
    head,row = check.records(folder/'stdout.jsonl',2)
    check.compare_prediction(head,row,CASES[stage],SCOPE,512,18224 if stage=='443' else 0)
    min_ns = round(1e6*(head['load_ms']+row['step_ms']))-1000
    bounds = check.timing(folder,'layer-'+stage,boot[:-1],True,min_ns)
    observed = check.observer(folder,boot[:-1],None,intervals,bounds)
    return dict(stage='layer-'+stage,layer_preview_match=True,observer=observed,
                binary_sha256=hashes['pups-layer-trial'],input_sha256=hashes[stage+'.u32'],
                console_qualified=False,admission_checked=False,inference_supported=False)


def main(args):
    p = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('stage',choices=list(CASES))
    p.add_argument('receipt',type=Path)
    p.add_argument('--trials',type=Path,required=True)
    p.add_argument('--intervals',type=int,required=True)
    opt = p.parse_args(args)
    try:
        result = review(opt.stage,opt.receipt,opt.trials,opt.intervals)
    except (ValueError,RecursionError,OSError) as exc:
        print(f'Stop. {exc}',file=sys.stderr)
        return exc.status if isinstance(exc,check.FailedStatus) else 1
    print(json.dumps(result))
    return 0


if __name__=='__main__':
    sys.exit(main(sys.argv[1:]))
