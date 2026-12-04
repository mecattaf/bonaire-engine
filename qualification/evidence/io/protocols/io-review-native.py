#!/usr/bin/env python3
"""Independent ELF/PKRN I/O ABI review; no compiler helper imports or GPU use."""
import hashlib
import json
from pathlib import Path
import struct
import sys


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    object_path, assembly_path, bundle_path, manifest_path, source_path, output_path = map(Path, sys.argv[1:])
    data = object_path.read_bytes()
    assert data[:6] == b'\x7fELF\x02\x01'
    assert struct.unpack_from('<HH', data, 16) == (1, 224)
    shoff = struct.unpack_from('<Q', data, 40)[0]
    entsize, count, string_index = struct.unpack_from('<HHH', data, 58)
    assert entsize == 64
    sections = [struct.unpack_from('<IIQQQQIIQQ', data, shoff + i*entsize) for i in range(count)]
    def content(section):
        return data[section[4]:section[4]+section[5]]
    def string(table, offset):
        return table[offset:table.index(b'\0', offset)].decode()
    strings = content(sections[string_index])
    by_name = {string(strings, sec[0]): sec for sec in sections}
    symbols = {}
    for sec in sections:
        if sec[1] != 2:
            continue
        symstr = content(sections[sec[6]])
        for offset in range(0, sec[5], sec[9]):
            name, info, other, index, value, size = struct.unpack_from('<IBBHQQ', content(sec), offset)
            if name:
                symbols[string(symstr, name)] = (index, value, size)
    text = content(by_name['.text'])
    index, descriptor_at, size = symbols['ptq_embedding.kd']
    assert size == 64
    descriptor = content(sections[index])[descriptor_at:descriptor_at+size]
    lds, scratch, kernarg = struct.unpack_from('<III', descriptor)
    rsrc1, rsrc2, properties = struct.unpack_from('<IIH', descriptor, 48)
    assert (lds, scratch, kernarg, properties) == (0, 0, 40, 9)
    assert ((rsrc2 >> 1) & 31) == 6 and rsrc2 & 1 == 0
    assert (rsrc1 >> 18) & 3 == 3  # FP16/64 no-flush mode
    assert (rsrc1 >> 12) & 3 == 0  # FP32 round nearest even
    assert (rsrc1 >> 14) & 3 == 0  # FP16/64 round nearest even

    bundle = bundle_path.read_bytes()
    magic, kernels, text_size = struct.unpack_from('<4sII', bundle)
    assert (magic, kernels, text_size) == (b'PKRN', 1, len(text))
    name, entry, b_rsrc1, b_rsrc2, user_sgprs, kernarg_sgpr = struct.unpack_from('<32sIIIII', bundle, 12)
    assert name.split(b'\0')[0] == b'ptq_embedding'
    assert (entry, b_rsrc1, b_rsrc2, user_sgprs, kernarg_sgpr) == (symbols['ptq_embedding'][1], rsrc1, rsrc2, 6, 4)
    assert bundle[64:] == text  # 12-byte header + 52-byte record
    manifest = json.loads(manifest_path.read_text())
    assert manifest['target'] == 'gfx704'
    assert manifest['status'] == 'builds'
    assert manifest['bundle_sha256'] == sha(bundle)
    assert manifest['text_sha256'] == sha(text)
    assert manifest['source_sha256'] == sha(source_path.read_bytes())
    k = manifest['kernels'][0]
    assert k['kernarg_size'] == kernarg
    assert k['descriptor_sha256'] == sha(descriptor)
    assert k['local_dims'] == [256, 1, 1] and k['wavefront_size'] == 64
    assert [(a['offset'], a['size']) for a in k['kernarg_schema']] == [(0,8),(8,8),(16,8),(24,8),(32,4),(36,4)]
    assembly = assembly_path.read_text()
    assert manifest['audit']['assembly_sha256'] == sha(assembly.encode())
    assert 's[4:5], 0x0' in assembly and 'v_cvt_f32_f16' in assembly
    assert '.amdhsa_float_denorm_mode_16_64 3' in assembly
    assert '.amdhsa_kernarg_size 40' in assembly
    assert '.amdgcn_target "amdgcn-amd-amdhsa--gfx704"' in assembly
    source = source_path.read_text()
    assert 'if(!rows || (rows&63u) || !columns || (columns&127u))' in source
    assert source.index('if(!rows') < source.index('uint token=tokens[GID]')
    result = {'schema_version': 1, 'status': 'pass', 'location': 'lab-static',
              'contains_gpu_execution': False, 'ps4_qualified': False,
              'review_protocol_sha256': sha(Path(__file__).read_bytes()),
              'inputs': {str(p): sha(p.read_bytes()) for p in
                         [object_path, assembly_path, bundle_path, manifest_path, source_path]},
              'target': 'gfx704', 'compiler_object_and_bundle_text_equal': True,
              'descriptor_and_manifest_equal': True,
              'rsrc1': rsrc1, 'rsrc2': rsrc2, 'kernarg_bytes': kernarg,
              'user_sgprs': 6, 'kernarg_sgpr': 4, 'local_dims': [256,1,1],
              'fp16_denorm_mode': 3, 'fp16_min_subnormal_is_normal_fp32': True,
              'shape_rejection_precedes_token_read_in_source': True}
    output_path.write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps({'status': 'pass', 'source_sha256': manifest['source_sha256'],
                      'bundle_sha256': manifest['bundle_sha256'], 'kernarg_bytes': kernarg}))


if __name__ == '__main__':
    main()
