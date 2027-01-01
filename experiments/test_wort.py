# SPDX-License-Identifier: MPL-2.0
import unittest
from unittest.mock import Mock
from wort import lexicon, parse, candidates, interpret
from wort_panel import rows
from wort_flower import Book, valid, tasks
from wort_gallery import exhibit
from wort_diagnostics import incremental
from wort_run import stable


class Wort(unittest.TestCase):
    def setUp(self):
        self.d = lexicon()

    def test_perspective(self):
        for text in [
            "red objects left of the green object",
            "the green object with red objects left of it",
            "red objects where the green object is right of them",
            "to the left of the green object stand red objects",
        ]:
            self.assertEqual(
                interpret("count " + text, self.d, "graph", None), (0, 0, 0, 0, 0)
            )

    def test_pairs(self):
        for panel in ["dev", "Smoke"]:
            for q, g, b, f in rows(panel):
                s = parse(q, self.d)
                if "near here" in q:
                    self.assertIn("unsupported constraint", s.unresolved)
                    self.assertEqual(candidates(s)[1]["action"], "reject")
                    continue
                self.assertEqual(s.reverse, b, q)
                self.assertEqual(candidates(s)[0], [g], q)

    def test_alternatives(self):
        s = parse("count red objects right or left of the green object", self.d)
        self.assertEqual(candidates(s, 1)[1]["action"], "clarify")
        self.assertEqual(candidates(s, 2)[1]["scored"], 2)
        self.assertEqual(candidates(s, 2, "full")[1]["scored"], 96)
        for rel in [
            "left and right",
            "not left",
            "left excluding cubes",
            "near",
            "left or beyond",
            "left of red objects right",
        ]:
            self.assertFalse(
                candidates(
                    parse("count red objects " + rel + " of the green object", self.d)
                )[0]
            )

    def test_senses(self):
        self.assertEqual(len(self.d["left"]), 3)
        self.assertEqual(self.d["counts"][0], self.d["count"][0])

    def test_claims(self):
        b = Book()
        self.assertEqual(b.status("x", "red"), "missing")
        for v, state in [(None, "unknown"), (False, "false"), (True, "disputed")]:
            b.observe("x", "red", v, "fixture")
            self.assertEqual(b.status("x", "red"), state)
        self.assertEqual(len(b.claims["x", "red"]), 3)

    def test_teach(self):
        b = Book()
        self.assertEqual(b.use("draw a schnockel"), "unknown")
        self.assertTrue(b.read("A Schnockel is a red flower with seven petals."))
        for i, q in enumerate(tasks("schnockel", 7)):
            self.assertTrue(valid(i, b.use(q), "red", 7), q)
        self.assertEqual(b.use("draw a blue schnockel"), "contradiction")
        b.teach("schnockel", "purple", 5, "revision")
        self.assertEqual(b.use("how many petals do two schnockels have?"), 10)
        b.rollback("schnockel", 1)
        self.assertEqual(len(b.history["schnockel"]), 3)
        self.assertEqual(b.use("how many petals do two schnockels have?"), 14)

    def test_incremental(self):
        self.assertFalse(any(r["executed"] for r in incremental()))
        self.assertEqual(incremental()[-1]["choices"], ["relative"])

    def test_exhibit(self):
        self.assertIn("contradiction", exhibit())

    def test_replay(self):
        model = Mock()
        model.slot.return_value = (1, 0, 0, 0, 0)
        self.assertEqual(
            interpret(
                "count red objects left of the green object", self.d, "hybrid", model
            )[0],
            1,
        )
        self.assertNotEqual(
            stable({"ns": 3, "answer": 0}), stable({"ns": 4, "answer": 1})
        )
