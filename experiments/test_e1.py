import unittest

from e1_review import audit, contrast, decision


class ObserverReview(unittest.TestCase):
    def test_rank_pairing_and_noise(self):
        reference = [(100,)] * 24
        rows = [(100+i,) for i in reversed(range(24))]
        result = contrast(rows, reference)
        self.assertEqual(result[:4], (11.5, 11.5, 6, 17))
        zero = contrast(reference, reference)
        self.assertEqual(decision(result, zero), "material")
        self.assertEqual(decision(zero, zero), "small")
        self.assertEqual(decision(result, result), "uncertain")

    def test_incomplete_or_mistimed(self):
        for rows in ([], [["scalar", "S", 0, 200000, 1, 0, 0, 0, 1]]):
            with self.assertRaises(ValueError):
                audit(dict(meta=dict(joules=None), blocks=[rows]*24))
