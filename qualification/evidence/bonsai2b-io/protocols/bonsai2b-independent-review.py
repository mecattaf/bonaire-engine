#!/usr/bin/env python3
"""Independent block-512 basis and ELF/PKRN checks; CPU/static only."""
import hashlib
import json
import os
os.environ['OPENBLAS_NUM_THREADS'] = '1'
from pathlib import Path
import struct
import sys
import numpy as np

SOURCE = Path('/tmp/bonaire-models-dec04')
sys.path.insert(0, str(SOURCE))
from references.io_paths_v2 import transform_v2


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    scale = np.float32(float.fromhex('0x1.6a09e6p-5'))
    assert struct.unpack('<I', struct.pack('<f', scale))[0] == 0x3d3504f3
    cases = []
    rng = np.random.default_rng(20261204)
    for width in (2048, 6144):
        signs = rng.choice((-1, 1), size=width).astype(np.float32)
        for column in (0, 1, 255, 511, 512, width-1):
            x = np.zeros(width, dtype=np.float32)
            x[column] = 1
            start = column // 512 * 512
            within = column % 512
            for inverse in (False, True):
                expected = np.zeros(width, dtype=np.float32)
                for row in range(512):
                    parity = -1 if (row & within).bit_count() & 1 else 1
                    sign = signs[start+row] if inverse else signs[column]
                    expected[start+row] = np.float32(parity) * scale * sign
                actual = transform_v2(x, signs, inverse=inverse)
                # Signed zero outside the active block is numerically zero;
                # compare every nonzero coefficient at its exact F32 bits.
                assert np.array_equal(actual, expected)
                assert np.array_equal(actual[start:start+512].view('<u4'),
                                      expected[start:start+512].view('<u4'))
                cases.append({'width':width, 'column':column, 'inverse':inverse,
                              'exact_nonzero_bits_and_block_support':True})

    build = Path('/tmp/bonaire-2b-native-dec04')
    obj = (build/'kernels.o').read_bytes()
    assert obj[:6] == b'\x7fELF\x02\x01'
    assert struct.unpack_from('<HH', obj, 16) == (1,224)
    shoff = struct.unpack_from('<Q', obj, 40)[0]
    size, count, string_index = struct.unpack_from('<HHH', obj, 58)
    assert size == 64
    sections = [struct.unpack_from('<IIQQQQIIQQ',obj,shoff+i*size) for i in range(count)]
    def content(section): return obj[section[4]:section[4]+section[5]]
    def string(table, offset): return table[offset:table.index(b'\0',offset)].decode()
    names = content(sections[string_index])
    sections_by_name = {string(names,s[0]):s for s in sections}
    symbols = {}
    for s in sections:
        if s[1] == 2:
            table = content(sections[s[6]])
            for offset in range(0,s[5],s[9]):
                name,info,other,index,value,length = struct.unpack_from('<IBBHQQ',content(s),offset)
                if name: symbols[string(table,name)] = (index,value,length)
    text = content(sections_by_name['.text'])
    bundle = (build/'kernels.bin').read_bytes()
    assert struct.unpack_from('<4sII',bundle) == (b'PKRN',2,len(text))
    assert bundle[12+2*52:] == text
    manifest = json.loads((build/'manifest.json').read_text())
    assert manifest['bundle_sha256'] == hashlib.sha256(bundle).hexdigest()
    assert manifest['audit']['assembly_sha256'] == sha(build/'kernels.s')
    native = []
    for i,k in enumerate(manifest['kernels']):
        name,entry,rsrc1,rsrc2,user,kernarg_sgpr = struct.unpack_from('<32sIIIII',bundle,12+i*52)
        assert name.split(b'\0')[0].decode() == k['name']
        sec,at,length = symbols[k['name']+'.kd']
        assert length == 64
        descriptor = content(sections[sec])[at:at+64]
        assert struct.unpack_from('<III',descriptor) == (2048,0,28)
        d_rsrc1,d_rsrc2,props = struct.unpack_from('<IIH',descriptor,48)
        assert props == 9 and (user,kernarg_sgpr) == (6,4)
        assert rsrc1 == d_rsrc1 == k['rsrc1']
        assert rsrc2 == d_rsrc2 | (4 << 15) == k['rsrc2']
        assert entry == symbols[k['name']][1] == k['entry_offset']
        assert k['entry_text_bytes'] == symbols[k['name']][2]
        assert hashlib.sha256(descriptor).hexdigest() == k['descriptor_sha256']
        assert [(a['offset'],a['size']) for a in k['kernarg_schema']] == [(0,8),(8,8),(16,8),(24,4)]
        assert k['local_dims'] == [256,1,1] and k['wavefront_size'] == 64
        native.append({'kernel':k['name'],'entry':entry,'kernarg_bytes':28,
                       'lds_bytes':2048,'scratch_bytes':0,'descriptor_matches':True})
    source = (SOURCE/'kernels/qwen35/basics-v2.cl').read_text()
    assert source.index('if(sign_width!=2048u && sign_width!=6144u)return;') < source.index('float value=x[base+at]')
    assert '0x1.6a09e6p-5f' in source
    assembly = (build/'kernels.s').read_text()
    assert 's_cmpk_lg_i32 s0, 0x800' in assembly
    assert '.amdhsa_kernarg_size 28' in assembly
    assert manifest['source_sha256'] == sha(SOURCE/'kernels/qwen35/basics-v2.cl')
    assert manifest['status'] == 'builds' and manifest['target'] == 'gfx704'
    result = {'schema_version':1,'status':'pass','evidence_location':'lab-cpu-static',
              'contains_gpu_execution':False,'contains_full_model_execution':False,'ps4_qualified':False,
              'basis_cases':cases,'native_cases':native,
              'source_hashes':{str(p):sha(p) for p in
                [Path(__file__),SOURCE/'references/io_paths_v2.py',SOURCE/'kernels/qwen35/basics-v2.cl',
                 build/'kernels.o',build/'kernels.s',build/'kernels.bin',build/'manifest.json']}}
    (Path(__file__).parent/'independent-review.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'status':'pass','basis_cases':len(cases),'native_cases':len(native)}))


if __name__ == '__main__': main()
