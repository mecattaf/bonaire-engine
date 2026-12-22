# SPDX-License-Identifier: GPL-3.0-only
"""Read-only preflight of an existing, separate NFSv3 Pups storage mount."""
import argparse
from contextlib import ExitStack
from ipaddress import IPv4Address
import json
import os
import re
import stat
import sys


FILES = {
    'bank/experts.bin': 40*256*850688,
    'bank/slots.sha256': 40*256*32,
    'pages/engram.bin': 128*8447*4096,
    'pages/pages.sha256': 128*8447*32,
}


class Mismatch(ValueError):
    """Only static, non-identifying messages are safe for diagnostics."""


def require(ok, message):
    if not ok:
        raise Mismatch(message)


def proc(name):
    with open('/proc/self/'+name, encoding='ascii', errors='surrogateescape') as f:
        text = f.read(1048577)
    require(len(text) <= 1048576 and text.endswith('\n'), 'oversized or truncated proc file')
    return text.splitlines()


def volumes(lines):
    """Match the recorded kernel's client table. Peer, port and FSID use hex. DEV is decimal."""
    require(lines and lines[0].split() == 'NV SERVER PORT DEV FSID FSC'.split(), 'volume header')
    by_device = {}
    seen = set()
    for line in lines[1:]:
        fields = line.split()
        require(len(fields) == 6, 'volume fields')
        vers, peer, port, dev, fsid, fsc = fields
        require(vers == 'v3' and fsc == 'no' and re.fullmatch('[a-f0-9]{8}', peer)
                and re.fullmatch('[a-f0-9]{1,4}', port) and re.fullmatch('[0-9]+:[0-9]+', dev)
                and re.fullmatch('[a-f0-9]{1,16}:0', fsid), 'unexpected NFS volume')
        identity = (int(peer,16), int(port,16), int(fsid[:-2],16))
        require(dev not in by_device and identity not in seen, 'duplicate device or NFS identity')
        seen.add(identity)
        by_device[dev] = identity
    return by_device


def options(raw):
    result = {}
    for item in raw.split(','):
        key, sep, value = item.partition('=')
        require(key and key not in result and (not sep or value), 'duplicate or malformed option')
        result[key] = value
    return result


def inspect(plan, read=proc):
    """The two exact mount targets must each have an unambiguous volume and expected peer."""
    address = int(IPv4Address(plan.server))
    for path in (plan.root_export, plan.model_export, plan.model):
        require(re.fullmatch(r'(/[A-Za-z0-9_.-]+)+', path)
                and not {'.','..'}.intersection(path.split('/')), 'invalid absolute path')
    a, b = plan.root_export+'/', plan.model_export+'/'
    require(not (a.startswith(b) or b.startswith(a)), 'overlapping export paths')
    require(0 < plan.root_fsid < 2**31 and 0 < plan.model_fsid < 2**31
            and plan.root_fsid != plan.model_fsid, 'expected distinct numeric export IDs')
    table = volumes(read('net/nfsfs/volumes'))
    matches = {}
    for line in read('mountinfo'):
        left, sep, right = line.partition(' - ')
        parts = left.split()
        require(sep and len(parts) >= 6, 'malformed mountinfo')
        mount_id, _, dev, base, target, flags = parts[:6]
        if target not in ('/', plan.model):
            continue
        model = target != '/'
        kind = 'model' if model else 'root'
        require(kind not in matches and base == '/' and re.fullmatch('[1-9][0-9]*',mount_id),
                'ambiguous mount')
        require(len(right.split())==3, 'mount details')
        fs, source, params = right.split()
        export = plan.model_export if model else plan.root_export
        fsid = plan.model_fsid if model else plan.root_fsid
        require(fs=='nfs' and source==plan.server+':'+export and
                table.get(dev)==(address,2049,fsid), 'source, volume or peer mismatch')
        mount = options(flags)
        mode, other = ('ro','rw') if model else ('rw','ro')
        require(mount.get(mode)=='' and other not in mount and
                (not model or (mount.get('noatime')=='' and
                 not {'relatime','strictatime','atime'}.intersection(mount))), 'unexpected VFS options')
        server = options(params)
        rsize = 1048576 if model else 4096
        expected = dict(vers='3', proto='tcp', hard='', nolock='', addr=plan.server,
                        port='2049', rsize=str(rsize))
        require(expected.items() <= server.items() and
                server.get('mountport','20048')=='20048' and
                server.get('mountproto','tcp')=='tcp' and
                server.get('mountaddr',plan.server)==plan.server and
                not {'soft','softerr','softreval','nosharecache','lock'}.intersection(server),
                'unexpected NFS protocol or negotiated size')
        matches[kind] = dict(mount_id=int(mount_id), device=dev, rsize=rsize, fsid=fsid)
    require(matches.keys()=={'root','model'} and
            matches['model']['mount_id']!=matches['root']['mount_id'], 'missing or aliased mount')
    return matches


def verify_fd(expected, size, info, fdinfo):
    ids = [line.split() for line in fdinfo if line.startswith('mnt_id:')]
    require(ids == [['mnt_id:',str(expected['mount_id'])]] and
            f'{os.major(info.st_dev)}:{os.minor(info.st_dev)}'==expected['device'],
            'file on wrong mount')
    require(stat.S_ISREG(info.st_mode) and info.st_size==size, 'wrong file type or size')


def preflight(plan, read=proc):
    # Check that the designated mount already exists before looking up any files.
    before = inspect(plan,read)
    flags = os.O_PATH | os.O_NOFOLLOW | os.O_CLOEXEC
    with ExitStack() as stack:
        def opened(path, parent, extra=0):
            fd = os.open(path,flags|extra,dir_fd=parent)
            stack.callback(os.close,fd)
            return fd
        folder = opened('/',None,os.O_DIRECTORY)
        for part in plan.model.split('/')[1:]:
            folder = opened(part,folder,os.O_DIRECTORY)
        for path,size in FILES.items():
            parent, name = path.split('/')
            fd = opened(name,opened(parent,folder,os.O_DIRECTORY))
            verify_fd(before['model'],size,os.fstat(fd),read(f'fdinfo/{fd}'))
        require(before == inspect(plan,read), 'mount changed during preflight')
    return dict(schema='pups-nfs-check-v1', **before, files_checked=len(FILES),
                contents_verified=False, export_verified=False, admission_checked=False,
                console_qualified=False)


def main(argv):
    p = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('server','root-export','model-export','model'):
        p.add_argument('--'+name,required=True)
    for name in ('root-fsid','model-fsid'):
        p.add_argument('--'+name,required=True,type=int,help='expected decimal export ID')
    args = p.parse_args(argv)
    try:
        result = preflight(args)
    except (OSError,ValueError) as exc:
        # Keep server names, addresses and local paths out of the report.
        why = str(exc) if isinstance(exc,Mismatch) else 'metadata unavailable or invalid input'
        print('Stop. '+why+'.',file=sys.stderr)
        return 1
    print(json.dumps(result))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
