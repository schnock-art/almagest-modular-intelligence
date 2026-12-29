# SPDX-License-Identifier: MPL-2.0
from unittest import TestCase
from itertools import product
from lc_cli import dialogue, dispatch
from lc_gallery import collaborate, gallery
from lc_questions import plan, revise, POLICIES
from lc_language import interpret, decide, Concept, Reading
from lc_world import world
from lc_extra import shortcut
from lc_preference import play


class TestClarification(TestCase):
    def test_history(self):
        d = dialogue()
        self.assertEqual(d["common"], 5)
        self.assertEqual(d["remaining"], [1, 3, 5, 7])
        self.assertEqual(d["verified"], "blue")

    def test_failures(self):
        w, _, _ = world(660000, 1, "balanced")
        ids, _, q = plan(w, "error", 0)
        for kind in ("decline", "ambiguous", "unknown", "contradictory", "incomplete"):
            self.assertEqual(revise(w, ids, q, (kind, 1)), (ids, None))
        self.assertEqual(revise(w, ids, q, ("answer", -1)), (ids, None))

    def test_language_reply(self):
        self.assertTrue(dispatch(["reply", "I decline"])["unresolved"])
        self.assertEqual(dispatch(["reply", "Blue"])["permissions"], [])
        from lc_replies import study

        self.assertEqual(study()["bounded"]["total"]["wrong"], 3)

    def test_private(self):
        w, _, _ = world(660000, 1, "unavailable")
        w["questions"] = [q for q in w["questions"] if q["private"]]
        for m in POLICIES:
            self.assertIsNone(plan(w, m, 0)[2])
        self.assertIsNone(shortcut(w)[2])

    def test_missing(self):
        for k in ("missing", "impossible"):
            w, _, _ = world(660000, 1, k)
            for m in POLICIES:
                self.assertEqual(plan(w, m, 0)[1:], (None, None))

    def test_authority(self):
        for text in (
            'She said "draw a tree".',
            "Can you draw a circle?",
            "Draw a tree and lock the gate.",
        ):
            self.assertEqual(interpret(text)["permissions"], [])
        self.assertIsNone(interpret("Draw a flower and export it.")["act"])

    def test_hard(self):
        self.assertEqual(
            decide([(1, 1, True), (2, 2, False)], [[1, 2]] * 2, "both", "linear"), 0
        )
        c = Concept("large", "height", "m", "garden", 10)
        with self.assertRaises(ValueError):
            c.evaluate(Reading(5, 1, "cm", "garden", "eye"))
        self.assertIsNone(c.evaluate(Reading(None, 0, "m", "garden", "eye")))

    def test_stable(self):
        for seed in range(20):
            for m in ("random", "informative"):
                r = play(seed, m)
                self.assertTrue(r["identified"])
                self.assertLessEqual(len(r["steps"]), 7)
        self.assertIsNone(play(0, "informative", "develop")["initial"])

    def test_art(self):
        self.assertEqual(gallery()["verified"], 8)
        self.assertEqual(
            {
                collaborate(seq)["remaining"][0]
                for seq in product(("left", "right"), repeat=3)
            },
            set(range(8)),
        )
        self.assertEqual(
            collaborate(["left", "reset"]),
            collaborate([]) | {"history": [[0, 7, 0], "reset"]},
        )
        self.assertEqual(collaborate(["reject"])["status"], "rejected")
        with self.assertRaises(ValueError):
            dispatch(["collaborate", "publish"])
