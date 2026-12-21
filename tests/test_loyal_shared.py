"""Exercise the data-only recount without an external checkout."""
from hashlib import sha256
import unittest
from unittest.mock import patch

from references import loyal_shared as ls


class SharedRecount(unittest.TestCase):
    def test_digest(self):
        path = ls.Path(__file__)
        data = path.read_bytes()
        self.assertEqual(ls.checked(path, sha256(data).hexdigest()), data)
        with self.assertRaises(ValueError):
            ls.checked(path, "0"*64)

    def test_balance(self):
        d = ls.delta(dict(a=1, b=0, c=0), dict(c=1, a=0, b=1))
        self.assertEqual((d["before"], d["after"], d["gained"], d["lost"]), (1, 2, 2, 1))
        self.assertEqual(d["change_pp"], 33.33333)
        for before, after in [({}, {}), ({"a": 0}, {"b": 1})]:
            with self.assertRaises(ValueError):
                ls.delta(before, after)
        with self.assertRaises(ValueError):
            ls.put({"k": 1}, "k", 0)
        with self.assertRaises(ValueError):
            ls.put({}, "k", 0.5)

    def test_equal_benchmark_weight(self):
        rows = [dict(kind="q", task=t, doc=i, state=s, reader=m,
                     acc=int(t == "mmlu_demo" and s == "M0"), acc_norm=int(s == "scaled"))
                for m in "ABC" for s in ("M0", "off", "scaled")
                for t in ("mmlu_demo", "winogrande", "arc_challenge", "hellaswag", "piqa")
                for i in range(3 if t == "mmlu_demo" else 1)]
        with patch.object(ls, "records", return_value=rows):
            result = ls.benchmarks(None, "bench")
            self.assertEqual(result["setup"]["A"]["change_pp"], 20)
            self.assertEqual(result["scaled"]["B"]["change_pp"], 60)
            rows.pop()
            with self.assertRaises(ValueError):
                ls.benchmarks(None, "bench")
