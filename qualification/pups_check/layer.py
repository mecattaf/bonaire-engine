# SPDX-License-Identifier: GPL-3.0-only
"""Compare one saved layer, grouped or control CPU prediction with its preview and time window."""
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
GROUP_SCOPE = 'attended grouped prefill, unqualified'
GROUP_DIRECTORY = check.NATIVE.parent / 'morning/drop'
GROUP_MANIFEST = '17a5b037cf01253a22ae3930af79af3bdc797a092c8a5ca875745cf0ffbbe11a'
REPLAY = 'dc3ae6d4769dc95f80dc88cc91553090d856ff1b38da4e0af47ff9d1a35195a3'
CASES = {**check.PREDICTIONS,
         '443': (443,25913,19378176,174,[248058,760,40,9764,2380],
                 [22.44838,14.653084,14.432283,14.320923,14.073421])}
# The fixed group combines requests before they reach the cache. Same bytes, no counted hits.
GROUP_CASES = {**check.PREDICTIONS, '443': (443,7689,*CASES['443'][2:])}


def release(folder, *, group=False):
    directory, pin, kind = ((GROUP_DIRECTORY,GROUP_MANIFEST,'group') if group
                            else (DIRECTORY,MANIFEST,'layer'))
    expected = check.read(directory/'SHA256SUMS')
    check.require(hashlib.sha256(expected).hexdigest()==pin and
                  check.read(folder/'SHA256SUMS')==expected,'wrong '+kind+' preview')
    hashes = {}
    for line in expected.decode('ascii').splitlines():
        digest,name = line.split('  ')
        check.require(check.digest(folder/name)==digest,'artifact mismatch '+name)
        hashes[name] = digest
    return hashes


def control_hits(slots, prompt):
    data = check.read(DIRECTORY.parent/'baseline443.json')
    check.require(hashlib.sha256(data).hexdigest()==REPLAY, 'wrong control replay')
    replay = json.loads(data)
    check.require(replay['input_sha256']==prompt and check.counter(slots)
                  and 256<=slots<=4096, 'control input or slots')
    return replay['hits'][slots-256]


def window(rows, bounds):
    # Each counter read occurs somewhere within its collection interval.
    # Enclose the operation with complete non-overlapping collections.
    left = max(i for i,r in enumerate(rows) if r['monotonic_ns']<=bounds[0])
    right = next(i for i,r in enumerate(rows) if r['monotonic_ns']-r['collection_ns']>=bounds[1])
    active = rows[left+1:right+1]  # baseline is absolute, subsequent samples are deltas
    fields = ('nfs_server_read_bytes nfs_read_ops nfs_read_extra_transmissions '
              'nfs_read_queue_ms nfs_read_rtt_ms nfs_read_execute_ms '
              'rx_bytes rx_dropped pgmajfault irq_count').split()
    return dict(first_interval=left+1,last_interval=right,nfs_rsize=rows[left]['nfs_rsize'],
                minimum_sampled_available_kib=min(r['mem_available_kib'] for r in rows[left:right+1]),
                trial_ns=bounds[1]-bounds[0],leading_ns=bounds[0]-rows[left]['monotonic_ns'],
                trailing_ns=rows[right]['monotonic_ns']-bounds[1],
                elapsed_ns=rows[right]['monotonic_ns']-rows[left]['monotonic_ns'],
                **{k:sum(r[k] for r in active) for k in fields})


def review(stage, folder, trials, intervals, control_trials=None, *, group=False):
    check.require(type(group) is bool and not (group and control_trials is not None),
                  'group and control are mutually exclusive')
    check.status(folder,'status')
    check.require(not check.read(folder/'stderr'),'trial diagnostics')
    boot = check.read(folder/'boot_id',37).decode('ascii')
    check.require(re.fullmatch(r'[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}\n',boot),'bad boot ID')
    check.require(stage in CASES,'unknown input')
    hashes = release(trials,group=group)
    head,row = check.records(folder/'stdout.jsonl',2)
    if control_trials is None:
        kind, cases, scope = ('group',GROUP_CASES,GROUP_SCOPE) if group else ('layer',CASES,SCOPE)
        hits = 18224 if stage=='443' and not group else 0
        check.compare_prediction(head,row,cases[stage],scope,512,hits)
        name = kind+'-'+stage
        binary = hashes['pups-'+kind+'-trial']
    else:
        check.require(stage=='443','control requires 443')
        binary = check.release(control_trials)['pups-trial']
        hits = control_hits(head.get('slots'),hashes['443.u32'])
        check.compare_prediction(head,row,CASES[stage],'attended, unqualified',256,hits)
        name = 'control-443'
    min_ns = round(1e6*(head['load_ms']+row['step_ms']))-1000
    bounds = check.timing(folder,name,boot[:-1],True,min_ns)
    rows = []
    observed = check.observer(folder,boot[:-1],None,intervals,bounds,samples=rows)
    result = dict(stage=name,layer_preview_match=control_trials is None and not group,observer=observed,
                control_replay_match=control_trials is not None,system_window=window(rows,bounds),
                slots=head['slots'],load_ms=head['load_ms'],step_ms=row['step_ms'],
                peak_kib=row['peak_kib'],expert_bytes=row['expert_bytes_total'],
                binary_sha256=binary,input_sha256=hashes[stage+'.u32'],
                console_qualified=False,admission_checked=False,inference_supported=False)
    if group:
        # Derived from the fixed candidate's policy, never a measurement of free memory.
        chunks = (row['positions']+63)//64
        width = min(chunks,8)
        result.update(group_preview_match=True,derived_group_width=width,
                      derived_reserve_bytes=(3440+2*chunks+4+12*width+8)*2**20)
    return result


def main(args):
    p = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('stage',choices=list(CASES))
    p.add_argument('receipt',type=Path)
    p.add_argument('--trials',type=Path,required=True)
    preview = p.add_mutually_exclusive_group()
    preview.add_argument('--control-trials',type=Path,help='only for the original binary on 443.u32')
    preview.add_argument('--group',action='store_true',help='--trials must point to the fixed group preview')
    p.add_argument('--intervals',type=int,required=True)
    opt = p.parse_args(args)
    try:
        result = review(opt.stage,opt.receipt,opt.trials,opt.intervals,opt.control_trials,group=opt.group)
    except (ValueError,RecursionError,OSError) as exc:
        print(f'Stop. {exc}',file=sys.stderr)
        return exc.status if isinstance(exc,check.FailedStatus) else 1
    print(json.dumps(result))
    return 0


if __name__=='__main__':
    sys.exit(main(sys.argv[1:]))
