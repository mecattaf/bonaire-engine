# SPDX-License-Identifier: GPL-3.0-only
"""Inspect a saved, bounded C7 idle recording. No sampling, control or admission."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

if __package__:
    from .check import FailedStatus, read, require, status
else:
    from check import FailedStatus, read, require, status

HEADER = ('monotonic_ns,ps4_c,k10_c,governor_level,mem_available_bytes,gtt_used_bytes,'
          'vram_used_bytes,dying_cgroups,fan_setpoint_c')
SECOND = 10**9


def integer(text):
    require(re.fullmatch(r'(?:0|[1-9][0-9]{0,19})',text) and int(text)<2**64,'bad counter')
    return int(text)


def degrees(text):
    require(re.fullmatch(r'[0-9]{1,3}\.[0-9]{3}',text) and 0<float(text)<82,'missing or hot sensor')
    return float(text)


def inspect(folder):
    status(folder,'status')
    require(not read(folder/'stderr'),'governor diagnostics')
    boot = read(folder/'boot_id',37).decode('ascii')
    require(re.fullmatch('[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}\n',boot),'bad boot ID')
    data = read(folder/'telemetry.csv',128*1024)
    head,*rows,tail = data.decode('ascii').split('\n')
    require(head==HEADER and not tail and len(rows)==301,'expected 301 complete samples')
    times, temps, memory = [], [], []
    for line in rows:
        at,ps4,k10,level,mem,gtt,vram,dying,fan = line.split(',')
        require(fan=='80.000' and level=='0','unexpected fan target or nonzero level')
        samples = degrees(ps4), degrees(k10)
        values = [integer(s) for s in (at,mem,gtt,vram,dying)]
        require(values[0]>0 and values[1]>0,'missing time or memory')
        times.append(values[0])
        memory.append(values[1])
        temps.append(samples)
    gaps = [b-a for a,b in zip(times,times[1:])]
    require(min(gaps)>=SECOND and times[-1]-times[0]>=300*SECOND,'inconsistent sample spacing')
    require(max(temps[0])<72,'initial post-cutoff cooldown unresolved')
    lease = read(folder/'lease',192).decode('ascii')
    require(lease.endswith('\n') and lease.count('\n')==1,'incomplete revocation')
    tag,owner,at,level,chunk,gap = lease[:-1].split(' ')
    require(tag=='BNRLEASE1' and owner==boot[:-1] and integer(at)>=times[-1]
            and (level,chunk,gap)==('4','64','0'),'missing final level-zero run revocation')
    return dict(scope='Saved idle CSV and revoked lease only. Physical review required.',
                console_qualified=False,admission_checked=False,starts_work=False,
                telemetry_sha256=hashlib.sha256(data).hexdigest(),
                samples=len(rows),span_ns=times[-1]-times[0],max_gap_ns=max(gaps),
                min_mem_available_bytes=min(memory),fan_target_c=80,revoked=True,
                first_c=temps[0],last_c=temps[-1],peak_c=list(map(max,zip(*temps))),
                constant_sensors=[len(set(t))==1 for t in zip(*temps)],
                largest_disagreement_c=round(max(abs(x-y) for x,y in temps),3),
                last_minute_change_c=[round(b-a,3) for a,b in zip(temps[-61],temps[-1])],
                last_60_intervals_ns=times[-1]-times[-61])


def main(args):
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('folder',type=Path)
    opt=p.parse_args(args)
    try:
        report=inspect(opt.folder)
    except (ValueError,OSError) as exc:
        print(f'Stop. {exc}',file=sys.stderr)
        return exc.status if isinstance(exc,FailedStatus) else 1
    print(json.dumps(report,indent=2))
    return 0


if __name__=='__main__':
    sys.exit(main(sys.argv[1:]))
