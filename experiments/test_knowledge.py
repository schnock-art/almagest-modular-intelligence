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

    def test_compression_can_hide_bad_dependencies(self):
        from knowledge_tables import expected
        def differences(depth):
            return sum(
                expected(39501, x, depth) != expected(39501, x, depth, True) for x in range(16)
            )
        self.assertGreater(differences(2), 0)
        self.assertEqual(differences(8), 0)

    def test_leakage_invalidates_reset(self):
        from knowledge import audit
        b = dict(obs=0, fit=0, work=0, validation=0, storage=0, planning=0,
                 maintenance=0, transport=0, refused=143, wrong=0)
        with self.assertRaisesRegex(ValueError, "leaked"):
            audit(11, {"reset": dict(loss=71500, bill=b, cells={"erased": 0})})
