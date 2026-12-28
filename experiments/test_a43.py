import unittest
from a43_learn import (
    Claim,
    learn,
    grammar,
    bit,
    execute,
    SPACE,
    first,
    dependence,
    prediction,
    update,
)


class Invariants(unittest.TestCase):
    def test_incompatible(self):
        c = Claim("red", "day", "a", ((1, 1), (1, 0)))
        self.assertIsNone(c.answer(1, "red", "day"))
        self.assertEqual(c.describe()["status"], "inconsistent")
        for x, y in ((128, 0), (-1, 1), (1, True), (0, 0.8)):
            with self.assertRaises(ValueError):
                update(1, x, y)

    def test_scope(self):
        c = Claim("red", "day", "b", ((1, 1),))
        self.assertEqual(c.answer(1, "red", "day"), 1)
        self.assertIsNone(c.answer(1, "red", "night"))
        self.assertIsNone(c.answer(1, "yellow", "day"))
        self.assertIsNone(c.answer(3, "red", "day"))

    def test_interaction(self):
        m = learn((x, bit(x, 2) ^ bit(x, 0)) for x in SPACE)
        self.assertEqual(m.bit_count(), 1)
        codes, forms, _ = grammar()
        self.assertEqual(dependence(forms[first(m)]), [0, 2])
        self.assertEqual(execute(codes[first(m)], 5), 0)
        self.assertEqual(prediction(m, 4), 1)

    def test_oov(self):
        self.assertFalse(learn((x, (x & 15).bit_count() % 2) for x in SPACE))
