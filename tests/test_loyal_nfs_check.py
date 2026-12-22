# SPDX-License-Identifier: GPL-3.0-only
"""Pure fixtures and mocked descriptors only. No live mounts, procfs or model files."""
from contextlib import redirect_stderr, redirect_stdout
import io
import os
import stat
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from qualification.pups_probe import nfs


ADDRESS = '192.0.2.10'
ARGS = dict(server=ADDRESS,root_export='/os',model_export='/data/pups',model='/mnt/pups',
            root_fsid=35,model_fsid=47)
VOLUMES = [
    'NV SERVER   PORT DEV          FSID                              FSC',
    'v3 c000020a  801 0:18         23:0                              no ',
    'v3 c000020a  801 0:19         2f:0                              no ',
]
PARAMS = ',wsize=4096,namlen=255,hard,nolock,proto=tcp,port=2049,mountport=20048,addr='+ADDRESS
ROOT = f'7 1 0:18 / / rw,noatime shared:2 - nfs {ADDRESS}:/os rw,vers=3,rsize=4096'+PARAMS
# Like the kernel, allow a writable superblock while requiring a read-only VFS mount.
MODEL = f'17 7 0:19 / /mnt/pups ro,noatime - nfs {ADDRESS}:/data/pups rw,vers=3,rsize=1048576'+PARAMS


def probe(volumes=VOLUMES, mounts=(ROOT, MODEL), **options):
    plan = SimpleNamespace(**{**ARGS, **options})
    return nfs.inspect(plan, {'net/nfsfs/volumes':volumes,'mountinfo':mounts}.__getitem__)


def regular(size):
    return SimpleNamespace(st_dev=os.makedev(0,19),st_size=size,st_mode=stat.S_IFREG|0o444)


class CheckNFS(unittest.TestCase):
    def test_numeric_identity_and_negotiation(self):
        report = probe()
        self.assertEqual(report['root'],dict(mount_id=7,device='0:18',fsid=35,rsize=4096))
        self.assertEqual(report['model'],dict(mount_id=17,device='0:19',fsid=47,rsize=1048576))
        self.assertEqual(report,probe(volumes=[VOLUMES[0],VOLUMES[2],VOLUMES[1]],
                                      mounts=(MODEL,ROOT)))

    def test_same_id_and_same_remote_fs_under_different_devices(self):
        for opts in [dict(model_fsid=35),
                     dict(volumes=VOLUMES[:2]+[VOLUMES[-1].replace('2f:0','23:0')]),
                     dict(volumes=VOLUMES+[VOLUMES[-1].replace('0:19','0:20')]),
                     dict(volumes=VOLUMES+[VOLUMES[-1].replace('2f:0','3a:0')]),
                     dict(mounts=(ROOT,MODEL.replace('0:19','0:18'))),
                     dict(mounts=(ROOT,MODEL.replace('17 7 ','7 7 ')))]:
            with self.assertRaises(ValueError):
                probe(**opts)

    def test_refuse_missing_malformed_ambiguous(self):
        for lines in ([],VOLUMES[:2],VOLUMES[1:],VOLUMES+['bad'],VOLUMES+[VOLUMES[1]]):
            with self.assertRaises(ValueError):
                probe(volumes=lines)
        for old,new in [('v3','v4'),('c000020a','c000020b'),('801','802'),
                        ('2f:0','2f:1'),('2f:0','2g:0'),('2f:0','47:0'),('no ','')]:
            with self.assertRaises(ValueError):
                probe(volumes=VOLUMES[:2]+[VOLUMES[-1].replace(old,new)])
        for rows in [(ROOT,), (MODEL,), (ROOT,ROOT,MODEL), (ROOT,MODEL,MODEL), (ROOT,'bad',MODEL)]:
            with self.assertRaises(ValueError):
                probe(mounts=rows)

    def test_exact_authority_and_options(self):
        for old,new in [('ro,noatime','rw,noatime'),('ro,noatime','ro,relatime'),
                        ('ro,noatime','ro,rw,noatime'),('1048576','65536'),
                        ('hard','soft'),('hard','hard,nosharecache'),('hard','hard,soft'),
                        ('hard','hard,rsize=1048576'),('vers=3','vers=4'),('proto=tcp','proto=udp'),
                        ('/data/pups','/os'),('port=2049','port=9999'),('addr='+ADDRESS,'addr=192.0.2.11'),
                        ('mountport=20048','mountport=20049'),('nolock','nolock,mountproto=udp'),
                        ('nolock','nolock,mountaddr=192.0.2.11'),('noatime','noatime,relatime')]:
            with self.subTest(old=old,new=new), self.assertRaises(ValueError):
                probe(mounts=(ROOT,MODEL.replace(old,new)))
        for opt in [dict(model='/mnt/../mnt/pups'),dict(model_export='/os/pups'),
                    dict(root_export='/data'),dict(model_fsid=-1),dict(root_fsid=36),
                    dict(server='nas.local'),dict(mounts=(ROOT.replace('rsize=4096','rsize=65536'),MODEL))]:
            with self.assertRaises(ValueError):
                probe(**opt)

    def test_descriptor_not_path_guess(self):
        target = probe()['model']
        fd = ['pos:\t0','mnt_id:\t17']
        nfs.verify_fd(target,64,regular(64),fd)
        for lines in ([],fd+fd,['mnt_id: 7'],['mnt_id: 17 7']):
            with self.assertRaises(ValueError):
                nfs.verify_fd(target,64,regular(64),lines)
        for attr,value in [('st_dev',os.makedev(0,18)),('st_mode',stat.S_IFLNK),('st_size',65)]:
            info = regular(64)
            setattr(info,attr,value)
            with self.assertRaises(ValueError):
                nfs.verify_fd(target,64,info,fd)

    def test_recheck_and_close_metadata_handles(self):
        for changed in (False,True):
            mounts = iter([[ROOT,MODEL],[ROOT,MODEL.replace('17 7 ','18 7 ') if changed else MODEL]])
            def read(name):
                if name=='mountinfo':
                    return next(mounts)
                if name=='net/nfsfs/volumes':
                    return VOLUMES
                self.assertTrue(name.startswith('fdinfo/'))
                return ['mnt_id: 17']
            with patch.object(nfs.os,'open',side_effect=range(3,14)) as opened, \
                    patch.object(nfs.os,'close') as closed, \
                    patch.object(nfs.os,'fstat',side_effect=map(regular,nfs.FILES.values())):
                if changed:
                    with self.assertRaisesRegex(ValueError,'mount changed'):
                        nfs.preflight(SimpleNamespace(**ARGS),read)
                else:
                    value = nfs.preflight(SimpleNamespace(**ARGS),read)
                    self.assertEqual(value['files_checked'],4)
                    self.assertFalse(any(value[k] for k in ('console_qualified','admission_checked',
                                                            'contents_verified','export_verified')))
                self.assertEqual([c.args[0] for c in closed.call_args_list],list(range(13,2,-1)))
                for call in opened.call_args_list:
                    self.assertEqual(call.args[1] & (os.O_PATH | os.O_NOFOLLOW),os.O_PATH | os.O_NOFOLLOW)

    def test_absent_proc_feature_stops_before_file_lookup(self):
        def absent(name):
            raise FileNotFoundError(name)
        with patch.object(nfs.os,'open') as opened:
            with self.assertRaises(FileNotFoundError):
                nfs.preflight(SimpleNamespace(**ARGS),absent)
            opened.assert_not_called()
        args = [v for k,val in ARGS.items() for v in ('--'+k.replace('_','-'),str(val))]
        with redirect_stdout(io.StringIO()) as out,redirect_stderr(io.StringIO()) as err, \
                patch.object(nfs,'preflight',side_effect=PermissionError(ADDRESS)):
            self.assertEqual(nfs.main(args),1)
            self.assertFalse(out.getvalue())
            self.assertNotIn(ADDRESS,err.getvalue())
