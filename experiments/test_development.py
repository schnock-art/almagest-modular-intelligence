import unittest
from development import deterministic, evaluate


class Gates(unittest.TestCase):
    def test_budget_and_correctness(self):
        data = [dict(seed=i, rows=dict(risk=dict(loss=90), eight=dict(loss=100)))
                for i in range(5)]
        self.assertEqual(evaluate("m3.6.1", data)[:2], (True, False))
        data[0]["rows"]["risk"]["loss"] = 101
        self.assertEqual(evaluate("m3.6.1", data)[:2], (False, False))
        data[1]["rows"]["risk"]["errors"] = 1
        self.assertEqual(evaluate("m3.6.1", data)[:2], (False, True))
        with self.assertRaises(ValueError):
            evaluate("m3.6.1", data[:1]*5)

    def test_replay_preserves_cost(self):
        self.assertEqual(deterministic([dict(ns=13, loss=12)]), [dict(loss=12)])
