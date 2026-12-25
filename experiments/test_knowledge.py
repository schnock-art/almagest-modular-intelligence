from copy import deepcopy
import unittest
from knowledge import evaluate


class Study(unittest.TestCase):
    def test_verify(self):
        def record(n):
            b = dict(obs=n, fit=0, work=0, validation=0, storage=0, planning=0,
                     maintenance=0, transport=0, refused=0, wrong=0)
            return dict(loss=n, bill=b)
        d = [dict(seed=39001+i, rows=dict(compact=record(95), retain=record(100))) for i in range(5)]
        self.assertEqual(evaluate("m3.7.0", d)[:2], (True, False))
        d[0]["rows"]["compact"] = record(96)
        self.assertEqual(evaluate("m3.7.0", d)[:2], (False, False))
        bad = deepcopy(d)
        bad[0]["rows"]["compact"]["loss"] = 0
        with self.assertRaises(ValueError):
            evaluate("m3.7.0", bad)
        with self.assertRaises(ValueError):
            evaluate("m3.7.0", d[::-1])
