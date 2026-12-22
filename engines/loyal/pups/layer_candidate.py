# SPDX-License-Identifier: GPL-3.0-only
"""Validate a private test link of the candidate object on Strix. Never runs accepted device work."""
import json
import os
from pathlib import Path
import platform
import subprocess
import tempfile

from .layer_lab import AVAILABLE, MIB, SLOT, LAYER, check, sha
from qualification.pups_check.check import PREDICTIONS, records

PINS = {
    'pups-layer-trial': 'e419b2febb3bc5183cfab2a74216c599f560a8f1e2d10462a15dd6fad2e0efac',
    'layer.o': '93bbed4bda5a8f7f6fbde16817a03f0997cbcbf202f155c284cbadc5479d2ff6',
    'test-layer-fixed': 'df087cb3fc928a1e9ee7545889328e58273d17fbafdb60f58c4e08b328b767c4',
    'test-layer': LAYER,
    'one.u32': '110a3fffafc92b01e8c967241e5bdf4651c93128160ae079e6b0a34a2a78f0f4',
    'coding.u32': '40f5dd18dc870a2df6182b88b532754a80798aee260982e9bb3c4ca9257dcc58',
}
MOCK = '/mock/layer-fixture'


def refusal(binary, name, args, expected, message, **env):
    result = subprocess.run(['./'+binary,'../source','..',*args],
                            env={**os.environ, **env},capture_output=True)
    check(result.returncode == expected and b'top5' not in result.stdout and
          message in result.stderr.decode())
    return dict(binary=binary, case=name, exit=result.returncode, no_prediction=True)


def negatives():
    guarded, fixed = 'pups-layer-trial','test-layer-fixed'
    argv = [MOCK,'one.u32','1']
    rows = [refusal(guarded, 'relative', ['mock',*argv[1:]],40,''),
            refusal(guarded, 'no_lease', argv,40,'refused'),
            refusal(guarded, 'option', [*argv,'avoid-softirq'],2,'usage'),
            refusal(fixed, 'hot', argv,40,'refused',TEST_HOT='1'),
            refusal(fixed, 'too_many', [*argv[:2],'65'],3,'run limit'),
            refusal('test-layer','withdrawn',['mock','../stripe/443.u32','1'],40,
                    'admission withdrawn',PUPS_LAYER_TRIP='1',PUPS_LAYER_CHUNKS='7')]
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'prompt'
        for name,data,reason in [('short',b'xxx','length'),('invalid',(248320).to_bytes(4,'little'),'token'),
                                 ('overflow',bytes(16384*4),'length')]:
            path.write_bytes(data)
            rows.append(refusal(fixed,name,[MOCK,str(path),'2'],3,reason))
    return rows


def review(key):
    short = key in PREDICTIONS
    n = PREDICTIONS[key][0] if short else int(key)
    count = 1 if short else 51
    path = Path(f'fixed-{key}.jsonl')
    header,*body = records(path,count+1)
    extra = (2*((n+63)//64)+4)*MIB
    slots = min(4096, (AVAILABLE-3440*MIB-extra)//SLOT)
    check(header['scope']=='attended layer prefill, unqualified' and header['slots']==slots
          and header['depth']==4 and header['chunk']==64 and header['context']==16384
          and header['policy']==2 and not any(header[k] for k in ('direct','aio_overlap','excluded')))
    for i,r in enumerate(body):
        check(not r['console_qualified'] and r['positions']==n+i and
              r['expert_bytes_total']==SLOT*(r['unique_total']-r['hits_total']))
    first,last = body[0],body[-1]
    if short:
        values = tuple(first[k] for k in ('positions','unique_total','engram_bytes_total','input_reads',
                                          'top5','logits'))
        check(values==PREDICTIONS[key] and first['hits_total']==0)
        prompt = Path(key+'.u32')
    else:
        folder = Path('../stripe')
        prompt = folder/(key+'.u32')
        evidence = json.loads((folder/f'check-{key}.json').read_text())
        ref, = (r for r in evidence['results'] if r['name']=='layer')
        lab = folder/f'layer-{key}.jsonl'
        check(sha(lab)==ref['trial_sha256'] and sha(prompt)==evidence['input_sha256'])
        check(first['expert_bytes_total']==ref['cold_floor']*SLOT)
        for a,b in zip(body,list(records(lab,count*2+2))[3::2],strict=True):
            for k in ('top5','logits','input_reads','unique_total','positions','engram_bytes_total'):
                check(a[k]==b[k])
    peak = last['peak_kib']
    check(peak*1024 <= AVAILABLE-432*MIB)
    return dict(case=key,prompt=n,predictions=count,input_sha256=sha(prompt),trial_sha256=sha(path),
                slots=slots,extra_bytes=extra,peak_kib=peak,printed_top5_match=True,
                prefill_fills=first['expert_bytes_total']//SLOT,
                decode_fills=(last['expert_bytes_total']-first['expert_bytes_total'])//SLOT,
                expert_bytes=last['expert_bytes_total'],engram_bytes=last['engram_bytes_total'])


if __name__ == '__main__':
    check(platform.node()=='strix-coordinator' and all(sha(Path(k))==v for k,v in PINS.items()))
    result = dict(scope='Strix only. Fixed object with private synthetic test link for positive cases.',
                  console_qualified=False, binaries_and_inputs=PINS, refusals=negatives(),
                  comparisons=[review(k) for k in ('one','coding','443','16320')])
    with Path('candidate.json').open('x') as out:
        print(json.dumps(result,indent=2,allow_nan=False),file=out)
