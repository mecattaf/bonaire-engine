"""Independent, tiny adjudications for the full read-only comparison."""
import ctypes
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import numpy as np

from references.loyal_pair import compare, assignments, hypothesis


def bits(x):
    v = np.asarray(x, dtype=np.float32).view(np.uint32)
    return ((v + 32767 + ((v>>16)&1)) >> 16).astype("<u2")


def pack(t):
    d = np.pad((t.ravel()+1).astype(int),(0,-t.size%5)).reshape(-1,5)
    return np.asarray(d @ np.array([1,3,9,27,81]),dtype=np.uint8)


class Envelope(unittest.TestCase):
    def test_windows(self):
        for size in (2048, 1250028):
            w = assignments.windows(size,512)
            self.assertEqual(len(set(w)),4)
            self.assertEqual(w[0],0)
            self.assertEqual(w[-1]+512,size)
            self.assertTrue(all(b-a>=512 for a,b in zip(w,w[1:])))

    def test_threshold(self):
        x = np.array([[2.,2.,0.,0.],[-2.,0.,2.,0.]])
        s = np.array([2.,2.])
        m = assignments.lexical(x,x/2,s)
        self.assertEqual((m["closest_at_scale"],m["magnitude_ordered"],m["count_optimal"]),(8,2,2))
        self.assertEqual(m["best_row_sse"],0)
        self.assertEqual(m["actual_sse"],0)
        m = assignments.lexical(x,-x/2,s)
        self.assertEqual(m["wrong_sign"],4)
        self.assertEqual(m["actual_sse"],64)

    def test_grid_decisions(self):
        # 43 full quartets and 21 empty, mean selected magnitude one.
        trits = np.zeros((1,256))
        trits[0,:172] = 1
        x = trits.copy()
        x[0,:4] = 1.5
        x[0,4:8] = .5
        codes = np.ones(64,dtype=int)
        codes[:2] = [3,0]
        self.assertEqual(assignments.grid(x,trits,np.ones(1),codes)["grid_errors"],0)
        codes[0] = 2
        codes[47] = 0
        result = assignments.grid(x,trits,np.ones(1),codes)
        self.assertEqual((result["exact_blocks"],result["grid_errors"],result["empty_errors"]),(0,2,1))

    def test_phase(self):
        t = np.arange(330)%3-1
        for off in range(7):
            np.testing.assert_array_equal(assignments.decode(pack(t),off,257),t[off:off+257])


@unittest.skipUnless(shutil.which("gcc"),"requires GNU C with _Float16")
class Native(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as d:
            so = Path(d)/"compare.so"
            subprocess.run(["gcc","-O2","-march=native","-fno-math-errno","-ffp-contract=off","-fno-strict-aliasing","-fPIC",
                            "-shared",str(Path(compare.__file__).with_suffix(".c")),"-lm","-o",so],
                           check=True)
            probe = Path(d)/"hypothesis.so"
            subprocess.run(["gcc","-O2","-ffp-contract=off","-fPIC","-shared",
                            str(Path(hypothesis.__file__).with_suffix(".c")),"-lm","-o",probe],
                           check=True)
            cls.fn = hypothesis.library(probe)
            cls.c = compare.Compare.__new__(compare.Compare)
            cls.c.fn = ctypes.CDLL(str(so)).distances
            cls.c.fn.argtypes = [ctypes.c_int,ctypes.c_size_t,ctypes.c_uint]+[ctypes.c_void_p]*7
            cls.c.fn.restype = None
        cls.c.levels = np.array([-.5,-.25,.25,.5],dtype="<f4")
        cls.c.signs = {n: np.where(np.arange(n)%7==0,-1.,1.).astype("<f4") for n in (512,2048)}

    def test_u8_and_malformed(self):
        q = np.tile(np.arange(256,dtype=np.uint8),257)
        s = np.linspace(.001,.12,q.size//128).astype("<f2")
        y = (q.astype("<f4")-127)*np.repeat(s.astype("<f4"),128)
        v = self.c.native(1,bits(y),q,s)
        self.assertEqual(v[6],q.size)
        with self.assertRaises(ValueError):
            self.c.native(1,bits(y),q[:-1],s)

    def test_lexical_hypothesis(self):
        x = np.zeros((7,128),dtype="<f4")
        x[:,:64:2] = 2
        x[:,1:64:2] = -2
        t = np.sign(x).astype("i1")
        s = np.full(7,2,dtype="<f2")
        def test():
            return hypothesis.check(self.fn,bits(x),np.concatenate([pack(t),s.view("u1")]))
        self.assertEqual(test()["exact"],7)
        x[:,64] = 1  # Exactly half the final scale. Strict threshold drops it.
        self.assertEqual(test()["ties_stored"],7)
        self.assertEqual(test()["mismatch_stored"],0)
        t[3,64] = 1
        self.assertEqual(test()["mismatch_stored"],1)
        s[2] = 0
        with self.assertRaises(ValueError):
            test()

    def test_lookup(self):
        t = (np.arange(256)%3-1).astype("i1")
        s = np.array([.125,.25],dtype="<f2")
        x = t*np.repeat(s.astype("<f4"),128)
        v = self.c.native(2,bits(x),pack(t),s)
        self.assertEqual(v[4],0)
        self.assertAlmostEqual(v[11],2)
        self.assertEqual(v[14],2)

    def test_original_and_hadamard(self):
        # Independent dense 512x512 matrix product. A single trit per
        # quartet and binary scales give an exact pre-normalization sum.
        h = np.array([[1.]])
        for _ in range(9):
            h = np.kron(h, [[1.,1.],[1.,-1.]])
        for width in (512,2048):
            t = np.zeros(width,dtype="i1")
            t[::4] = np.where(np.arange(width//4)%3==0,1,-1)
            q = np.full(width//16,228,dtype="u1")
            s = (1+np.arange(width//256)).astype("<f2")
            x = t*np.repeat(s.astype(float),256)*self.c.signs[width]
            x *= np.repeat(np.tile(1+self.c.levels,width//16),4)
            y = bits((x.reshape(-1,512)@h/np.sqrt(512.)).ravel())
            self.assertEqual(self.c.native(3,y,pack(t),s,q,width)[6],width)
            self.assertEqual(self.c.native(0,y,y)[4],0)
            z = assignments.transform(x.reshape(1,-1), np.ones(width))
            np.testing.assert_allclose(z.ravel(),(x.reshape(-1,512)@h/np.sqrt(512.)).ravel(),
                                       atol=1e-12)

    def test_zero_original(self):
        y = np.zeros(512,dtype="<u2")
        self.assertIsNone(compare.summary(self.c.native(0,y,y))["cosine"])
