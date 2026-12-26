import unittest

from e2_review import interval, verify, TOTAL


class E2Audit(unittest.TestCase):
    def test_paired_ranks(self):
        self.assertEqual(interval(list(reversed(range(16)))), (7.5, 3, 12))

    def test_reject_incomplete(self):
        for records in ([], [{}]*16):
            with self.assertRaises(ValueError):
                verify(records)

    def test_denominator(self):
        self.assertEqual(TOTAL, 16*(4*8192+32*1024+6*3*(4096+512+64+2)+48*512))
