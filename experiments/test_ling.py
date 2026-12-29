# SPDX-License-Identifier: MPL-2.0
import unittest
from ling_graph import build, compile_goal
from ling_bind import guarded
from ling_cards import scene, scope, paraphrase, diagnose
from ling_parse import candidates, interpret
from ling_trial import catalogue
from ling_gallery import gallery
from language import parse


class Foundations(unittest.TestCase):
    def test_old(self):
        self.assertEqual(parse("Count red objects.")["op"], "count")
        self.assertEqual(catalogue()["count"], [True, True])
        self.assertEqual(catalogue()["prove_causation"], [False, False])

    def test_denial(self):
        for steps in [
            [("before", [0, 0], [])],
            [("scene", [], []), ("not", [0], [])],
            [("quantity", [], [4, "m"]), ("convert", [0], ["s"])],
        ]:
            with self.assertRaises(ValueError):
                build(steps)
        self.assertFalse(
            compile_goal(("artwork", "flowers", "red", 5, ""))["authority"]
        )

    def test_binding(self):
        s = scene()
        self.assertEqual(guarded("count red flowers", s)["value"], 3)
        self.assertEqual(guarded("count red valves", s)["value"], 0)
        self.assertEqual(
            guarded("count red valves", dict(s, kinds=None))["decision"], "missing"
        )
        self.assertEqual(
            guarded("count red objects", dict(s, complete=False))["decision"], "missing"
        )

    def test_residual(self):
        text = "Draw five red flowers and sign the painting."
        r = guarded(text, scene())
        self.assertEqual(r["decision"], "partial")
        self.assertEqual(
            text[slice(*r["parsed"]["residual"][0]["span"])], " and sign the painting."
        )
        self.assertFalse(r["parsed"]["permissions"])

    def test_reference(self):
        s = scene()
        p = candidates("count red flowers left of it")
        self.assertEqual(interpret(p, s)["value"], 3)
        s["anchors"][0]["visible"] = True
        self.assertEqual(interpret(p, s)["decision"], "clarify")
        self.assertIsNone(interpret(p, s)["common"])
        s["anchors"][0]["x"] = 8
        self.assertEqual(interpret(p, s)["common"], 3)

    def test_scope(self):
        self.assertEqual([len(x["selected"]) for x in scope()["results"]], [5, 3, 0])
        self.assertTrue(
            diagnose("draw exactly 5 red flowers and at most 2 red flowers")[
                "contradiction"
            ]
        )
        self.assertEqual(len({tuple(v) for _, v in paraphrase()}), 1)

    def test_plates(self):
        self.assertEqual(sum(gallery()["exact"]), 1)
