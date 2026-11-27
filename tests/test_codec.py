import ctypes
import importlib.util
import math
import os
from pathlib import Path
import random
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from references.ptq_codec import decode_block, dequantize_block, decode_numpy, half, repack, unpack, scan_scales, repack_numpy, unpack_numpy
from references.fwht import transform, shader_order, transform_numpy


class CodecTests(unittest.TestCase):
    def test_half_subnormal_and_signed_zero(self):
        self.assertEqual(half(1), 2**-24)
        self.assertEqual(half(0x3ff), 1023*2**-24)
        self.assertEqual(math.copysign(1, half(0x8000)), -1)

    def test_all_byte_codes_and_positions(self):
        # Every possible byte in every packed position against independent
        # numpy indexing, including the 16/8/2 transition boundaries.
        import numpy as np
        raw = bytearray()
        for pos in range(26):
            for code in range(256):
                b = bytearray(28)
                b[pos] = code
                b[26:] = struct.pack('<H',0x3c00)
                raw.extend(b)
        a, scales = decode_numpy(raw)
        for i in range(len(raw)//28):
            scalar, bits = decode_block(raw[i*28:i*28+28])
            self.assertEqual(scalar, a[i].tolist())
            self.assertEqual(bits, int(scales[i]))
        self.assertTrue(np.isin(a, [0,1,2]).all())

    def test_lossless_tiling(self):
        for rows, cols in ((64,128),(128,256),(64,4096)):
            data = random.Random(rows+cols).randbytes(rows*(cols//128)*28)
            packed = repack(data,rows,cols)
            self.assertEqual(unpack(packed,rows,cols),data)
            self.assertEqual(repack_numpy(data,rows,cols),packed)
            self.assertEqual(unpack_numpy(packed,rows,cols),data)
            # Explicit dword/lane sample, independent of inverse function.
            self.assertEqual(packed[64*4:64*4+4], data[4:8])

    def test_reject_partial_tiles(self):
        for rows, cols in ((63,128),(64,127),(0,128)):
            with self.assertRaises(ValueError): repack(b'',rows,cols)

    def test_scale_scan(self):
        raw=b''.join(bytes(26)+struct.pack('<H',x) for x in (0,0x8000,1,0x3ff,0x400,0x3c00,0x7c00))
        self.assertEqual(scan_scales(raw),dict(blocks=7,zero=2,subnormal=2,nonfinite=1))

    def test_prism_c_and_mlx_oracles(self):
        import numpy as np
        path = os.environ.get('PRISM_ORACLE_SO')
        if not path:
            self.skipTest('set PRISM_ORACLE_SO to Strix-built exact Prism dequant oracle')
        spec = importlib.util.spec_from_file_location('mlx_codec',ROOT/'references/prism/mlx_codec.py')
        mlx=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mlx)
        oracle=ctypes.CDLL(path)
        fn=oracle.dequantize_row_ptq1_0
        fn.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_int64]
        blocks=[]
        for bits in (0,1,0x3ff,0x400,0x3555,0x3c00,0x8001):
            for code in range(256):
                blocks.append(bytes([code])*26+struct.pack('<H',bits))
        raw=b''.join(blocks)
        c=np.empty(len(blocks)*128,dtype=np.float32)
        source=ctypes.create_string_buffer(raw)
        fn(source,c.ctypes.data,len(c))
        a,d=decode_numpy(raw)
        expected=(a.astype(np.int16)-1).astype(np.float32)*d.view('<f2').astype(np.float32)[:,None]
        self.assertTrue(np.array_equal(c,expected.reshape(-1)))
        words,scales,biases=mlx.transcode(raw,(len(blocks),128),'PTQ1_0')
        unpacked=np.empty_like(a)
        for i in range(16):
            unpacked[:,i::16]=((words>>(2*i))&3).astype(np.uint8)
        self.assertTrue(np.array_equal(a,unpacked))
        self.assertTrue(np.array_equal(d,scales.view('<u2').reshape(-1)))
        # MLX affine reconstruction can differ at signed-zero bits; R1
        # compares trits and d bits, while dequant values compare numerically.
        self.assertTrue(np.array_equal(mlx.unpack(words,scales,biases),expected))


class FwhtTests(unittest.TestCase):
    def test_shader_butterfly_order_exact(self):
        for n in (1024,4096):
            r=random.Random(n)
            fixtures=[[0.0]*n,[1.0 if i==17 else 0 for i in range(n)],
                      [r.uniform(-4,4) for _ in range(n)]]
            signs=[r.choice((-1,1)) for _ in range(n)]
            for x in fixtures:
                reference=struct.pack('<'+'f'*n,*transform(x,signs))
                for wave in (32,64):
                    actual=struct.pack('<'+'f'*n,*shader_order(x,signs,block_size=wave))
                    self.assertEqual(reference,actual)
                self.assertEqual(reference,transform_numpy(x,signs,n).tobytes())

    def test_inverse_sign_placement(self):
        n=1024
        signs=[-1 if i%3 else 1 for i in range(n)]
        x=[float((i%11)-5) for i in range(n)]
        self.assertEqual(transform(transform(x,signs),signs,inverse=True),x)


if __name__=='__main__': unittest.main()
