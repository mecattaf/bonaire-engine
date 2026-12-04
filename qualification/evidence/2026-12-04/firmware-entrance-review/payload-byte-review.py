#!/usr/bin/env python3
"""Read payload bytes and compare an embedded loader; never execute them."""
import hashlib
import json
from pathlib import Path
import re

root = Path(__file__).resolve().parent
expected = {
    'WebKitty-linux-128mb.elf': ('d5d4c06b05c7bcb6d278a1f7138ab4744b04593116809fe19e789e9d31825d9a', 530104),
    'WebKitty-linux-2048mb.elf': ('9cd6d5958f12c15618aee76cd6458b78348378e4ae5fb2e1651306fe69ba0eda', 530104),
    'multiboot-beta9-linux-2048mb-14.02.bin': ('a2d752ce4102667257c746ccaebcc409a159ba2d4b545185033a0735b6c60f03', 538048),
}
records = {}
for name, (digest, size) in expected.items():
    data = (root/name).read_bytes()
    assert len(data) == size and hashlib.sha256(data).hexdigest() == digest
    strings = re.findall(rb'[ -~]{4,}', data)
    relevant = sorted({s.decode() for s in strings if any(x in s for x in
        [b'vram.txt', b'bootargs.txt', b'initramfs.cpio.gz', b'bzImage', b'/mnt/usb', b'/data/linux/boot', b'/user/system/boot'])})
    records[name] = {'sha256':digest, 'bytes':size, 'is_elf':data.startswith(b'\x7fELF'),
                     'relevant_printable_strings':relevant}
web = (root/'WebKitty-linux-2048mb.elf').read_bytes()
wrapped = (root/'multiboot-beta9-linux-2048mb-14.02.bin').read_bytes()
inner = web[4096:4096+521664]
assert len(inner) == 521664 and wrapped[16384:] == inner
result = {'schema_version':1,'status':'pass','scope':'read-only-payload-identity-and-wrapper-bytes',
          'payloads_executed':False,'ps4_qualified':False,
          'protocol_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'files':records,'multiboot_normal_wrapper_inner_loader':{
              'wrapper_file_offset':16384,'webkitty_elf_file_offset':4096,
              'bytes':521664,'byte_exact':True,'sha256':hashlib.sha256(inner).hexdigest()},
          'limit':'Printable strings and byte identity do not prove execution or a NixOS/WebKitty hardware combination'}
(root/'payload-byte-review.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'status':'pass','embedded_loader_bytes':len(inner),'byte_exact':True}))
