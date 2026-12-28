import unittest, importlib.util
from f34_text import Goal, parse, witness


class Language(unittest.TestCase):
    def test_coverage(self):
        p = parse("Draw five melancholic flowers.")
        self.assertEqual(p["unsupported"], ["melancholic"])
        self.assertEqual(p["goals"], [Goal("flowers", 5)])
        for t in (
            "Draw a few warm flowers.",
            "Draw three or four flowers.",
            "Draw warm flowers.",
            "Draw five cool warm flowers.",
            "Draw five flowers with red petals.",
            "Draw five flowers that are not mostly warm.",
        ):
            self.assertNotEqual(parse(t)["status"], "interpreted")
        with self.assertRaises(ValueError):
            parse("a" * 257)

    def test_common(self):
        for p in ("Draw four warm or cool suns", "Draw five suns in a row or a ring"):
            self.assertIsNone(witness(parse(p)["goals"]))
        self.assertEqual(
            witness(parse("Draw four warm or mostly warm suns")["goals"]),
            Goal("suns", 4, "warm"),
        )


@unittest.skipUnless(importlib.util.find_spec("cv2"), "O1 environment")
class Delivery(unittest.TestCase):
    def test_classes(self):
        from f34_trial import build, delivery, judge
        from f34_text import KINDS

        for k in KINDS:
            g = Goal(k, 4, "warm")
            img = delivery(g, build(g, 7))
            self.assertEqual([q for q in KINDS if judge(Goal(q, 4, "warm"), img)], [k])
            self.assertFalse(judge(g, delivery(g, build(g, 7), "lost")))

    def test_scope(self):
        from f34_session import trace

        t = "Draw five melancholic flowers."
        self.assertNotIn("visible", trace(t))
        self.assertFalse(trace(t, partial=True)["complete"])
        self.assertTrue(trace("Draw four warm or mostly warm flowers.")["complete"])
        self.assertNotIn("visible", trace("Draw several suns."))

    def test_restore(self):
        from f34_session import chain
        from f34_gallery import BRIEF, DIALOG

        states = chain(BRIEF, DIALOG)
        self.assertEqual(states[0], states[-1])
        with self.assertRaises(ValueError):
            chain(
                BRIEF,
                [
                    "Keep the tallest flower unchanged.",
                    "Move the tallest flower slightly to the left.",
                ],
            )
