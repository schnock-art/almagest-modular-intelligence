import unittest

from a2_review import reduce_blocks, savings


class A2Review(unittest.TestCase):
    def test_rank_direction_and_pairing(self):
        costs = [(i,) for i in range(1,13)]
        median, low, high = savings(costs, [(20,)]*12)
        self.assertAlmostEqual(median,67.5)
        self.assertAlmostEqual(low,50.)
        self.assertAlmostEqual(high,85.)

    def test_incomplete(self):
        with self.assertRaises(ValueError):
            reduce_blocks([])
        with self.assertRaises(ValueError):
            reduce_blocks([([], [1, 1, 2, []])]*12)
