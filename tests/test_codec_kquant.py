import ctypes
import os
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from references.kquant_codec import decode


class KquantCodecTests(unittest.TestCase):
    def test_numpy_against_exact_prism_dequant(self):
        import numpy as np
        path=os.environ.get('KQUANT_ORACLE_SO')
        if path is None:self.skipTest('set KQUANT_ORACLE_SO to exact Strix-built Prism oracle')
        oracle=ctypes.CDLL(path)
        for codec,symbol,size in [('Q4_K','dequantize_row_q4_K',144),('Q6_K','dequantize_row_q6_K',210)]:
            fn=getattr(oracle,symbol)
            fn.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_int64]
            rng=np.random.default_rng(size)
            for bits in (1,0x3ff,0x400,0x3555,0xbc00):
                raw=rng.integers(0,256,(256,size),dtype=np.uint8)
                if codec=='Q4_K':
                    raw[:,0]=bits&255;raw[:,1]=bits>>8
                    raw[:,2]=bits&255;raw[:,3]=bits>>8
                else:raw[:,208]=bits&255;raw[:,209]=bits>>8
                expected=np.empty((256,256),dtype=np.float32)
                fn(raw.ctypes.data,expected.ctypes.data,expected.size)
                actual=decode(raw.tobytes(),codec)
                self.assertTrue(np.array_equal(actual.view(np.uint32),expected.view(np.uint32)),(codec,bits))

    def test_truncated_block(self):
        for codec in ('Q4_K','Q6_K'):
            with self.assertRaises(ValueError):decode(bytes(17),codec)


if __name__=='__main__':unittest.main()
