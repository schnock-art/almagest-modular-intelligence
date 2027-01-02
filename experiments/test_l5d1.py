# SPDX-License-Identifier: MPL-2.0
import unittest
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
from random import Random
from l5d1 import Frame, Edit, execute, parse, policy, replace
from l5d1_run import read, seal
from l5d1_gallery import gallery
from l5d import read as legacy


class TestReply(unittest.TestCase):
    def setUp(self):
        self.q = Frame("colour", ("red", "blue"), "red")

    def test_regression(self):
        self.assertNotEqual(legacy("red"), Edit("select", "colour", ("red",)))
        self.assertEqual(parse(self.q, "red"), Edit("select", "colour", ("red",)))
        for values in [("red", "blue"), ("blue", "red"), ("a", "b", "c")]:
            self.assertEqual(
                parse(replace(self.q, values=values), "The second one.").args,
                (values[1],),
            )

    def test_scope(self):
        for s in ("", " ", "not red", "red or blue", "do not", "neither except red"):
            self.assertIsNone(parse(self.q, s, "repair"))
        self.assertIsNone(parse(self.q, "stop", speaker="linden"))
        self.assertIsNone(parse(replace(self.q, stale=("blue",)), "the second one"))
        self.assertIsNone(parse(replace(self.q, prior=""), "the other one"))
        self.assertEqual(
            parse(self.q, "both, but only on the outside").scope, "outside"
        )
        self.assertFalse(parse(self.q, "neither").positive)
        self.assertEqual(execute(self.q, parse(self.q, "stop")).left, 0)

    def test_revision(self):
        updated = execute(self.q, parse(self.q, "actually green"))
        self.assertEqual(updated.prior, "green")
        self.assertNotIn("green", self.q.values)
        self.assertEqual(parse(self.q, "rde", "repair").args, ("red",))
        self.assertIsNone(parse(Frame("number", ("15", "150")), "15o", "repair"))
        self.assertIsNone(parse(Frame("node", ("cat", "cut")), "cot", "repair"))

    def test_solver(self):
        # Enumerate every first split and recursively count identifiable leaves.
        def brute(xs, k):
            if len(xs) == 1:
                return xs[0] + 1
            if k == 0:
                return 0
            return max(
                sum(brute(g, k - 1) for g in parts)
                for bit in [1, 2, 4]
                if all(
                    parts := [
                        [x for x in xs if bool(x & bit) == v] for v in (True, False)
                    ]
                )
            )

        decide, optimal = policy(list(range(1, 17)), 1)
        for pool in combinations(range(8), 5):
            for k in range(5):
                self.assertEqual(optimal(pool, k)[0], brute(pool, k))
        self.assertIsNone(decide((0, 1), 0, "budget", Random(0)))

    def test_evidence(self):
        with TemporaryDirectory() as d:
            p = Path(d) / "data.json"
            seal(p, {"a": 1})
            seal(p, {"a": 1})
            with self.assertRaises(ValueError):
                seal(p, {"a": 2})
            p.write_text('["bad",{}]')
            with self.assertRaises(ValueError):
                read(p)

    def test_exhibit(self):
        html = gallery()
        self.assertIn("The second one.", html)
        self.assertNotIn("https:", html)
        self.assertNotIn("DATA", html)
