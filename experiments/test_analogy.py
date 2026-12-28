import unittest, importlib.util
from pathlib import Path


@unittest.skipUnless(
    importlib.util.find_spec("cv2")
    and (Path(__file__).resolve().parents[1] / "target/o1-lib").exists(),
    "M4 studio",
)
class Analogies(unittest.TestCase):
    def test_partial(self):
        from analog_world import paired, reference
        from analog import mapping, validate, acquire

        for family in ("grove", "fork", "transit", "pipeline"):
            a, b, c = paired(960000, family)
            for t in (b, c):
                for goal in ("whole", "near", "spread"):
                    choices, _, cut = mapping(a, t, goal)
                    self.assertFalse(cut)
                    self.assertEqual(set(choices), reference(a, t, goal))
                    if goal != "whole":
                        self.assertTrue(
                            all(validate(acquire(a, goal), t, goal, p) for p in choices)
                        )
            self.assertFalse(mapping(a, c, "whole")[0])
            self.assertTrue(mapping(a, c, "spread")[0])

    def test_limit(self):
        from analog import Scene, mapping, retrieve, acquire

        s = Scene(0, (0,) * 9, tuple((0, i, 2) for i in range(1, 9)))
        partial, n, cut = mapping(s, s, "near")
        self.assertTrue(cut and partial)
        self.assertEqual(n, 4096)
        first, _, work = retrieve([acquire(s, "near")], s, "near")
        self.assertNotIn("goal", first)
        self.assertTrue(work["cuts"])

    def test_invalid(self):
        from analog import Scene, Skill, acquire, transfer, cached
        from analog_world import sensitive

        with self.assertRaises(ValueError):
            Scene(0, (1, 2), ((0, 1, 2), (0, 1, 1)))
        s, t = sensitive(960001)
        with self.assertRaises(ValueError):
            Skill(s, "spread", ("cardinality",))
        k = acquire(s, "spread")
        with self.assertRaises(ValueError):
            transfer(k, t, "spread", ())
        cached.cache_clear()
        cached(k, s, "spread")
        with self.assertRaises(ValueError):
            cached(k, t, "spread")

    def test_counterexample(self):
        from analog import Scene, mapping, investigate, acquire, validate

        a = Scene(0, (0, 1, 2), ((0, 1, 1), (1, 2, 1)))
        b = Scene(0, (0, 1, 2), ((0, 1, 1), (1, 2, 1), (0, 2, 1)))
        self.assertEqual(investigate([a, b], "spread"), 2)
        self.assertIsNone(investigate([a, b], "near"))
        self.assertFalse(mapping(a, b, "whole")[0])
        self.assertFalse(
            validate(acquire(a, "spread"), b, "spread", [(i, i) for i in range(3)])
        )
        self.assertFalse(
            validate(acquire(a, "spread"), a, "spread", [(0, 0), (1, 0), (2, 2)])
        )
