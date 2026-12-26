import unittest

from a1_review import reduce_blocks


class A1Records(unittest.TestCase):
    def test_missing_and_duplicate_cells(self):
        with self.assertRaises(ValueError):
            reduce_blocks([])
        with self.assertRaises(ValueError):
            reduce_blocks([[[0, "plan"]]*15]*12)

    def test_units_and_bad_counter(self):
        def sample():
            return [[[d,a,3000000,6000000,1,3000001,7000000,8,[4]]
                     for d in (0,4,16)
                     for a in "plan direct reuse direct_fresh fresh".split()]
                    for _ in range(12)]
        rows = sample()
        ns, joules, _, _ = reduce_blocks(rows)[0,"plan"][0]
        self.assertEqual(ns,2)
        self.assertAlmostEqual(joules,3.6e-9,places=15)
        rows[0][0][5] = 1
        with self.assertRaises(ValueError):
            reduce_blocks(rows)
