import unittest
from a11_review import ranks, reduce_blocks, verify_coverage


class CatalogueReview(unittest.TestCase):
    def test_rank_direction(self):
        self.assertEqual(ranks(list(reversed(range(1,13)))), (6.5,3,10))

    def test_reject_coverage_gap(self):
        with self.assertRaises(ValueError):
            verify_coverage([])
        with self.assertRaises(ValueError):
            reduce_blocks({"coverage":[[22,[],[]]]})
