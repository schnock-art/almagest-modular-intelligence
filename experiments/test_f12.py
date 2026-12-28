import importlib.util, unittest


@unittest.skipUnless(importlib.util.find_spec("cv2"), "O1 environment")
class Graded(unittest.TestCase):
    def test_meaning(self):
        from f12_core import Grade, Reading, Concept, aggregate, allow

        c = Concept("near", "distance", "px", "canvas", 20)
        self.assertEqual(
            c.evaluate(Reading(10, 2, "px", "canvas", "sensor")),
            (Grade(0.4), Grade(0.6)),
        )
        self.assertIsNone(c.evaluate(Reading(None, 0, "px", "canvas", "missing")))
        with self.assertRaises(ValueError):
            c.evaluate(Reading(1, 0, "mm", "canvas", "sensor"))
        for x in (
            True,
            0.8,
            Reading(1, 0, "px", "canvas", "test"),
            {"confidence": 0.8},
        ):
            with self.assertRaises(TypeError):
                aggregate([x], "mean")
        for x in (True, -1, float("nan"), 1.01):
            with self.assertRaises(ValueError):
                Grade(x)
        with self.assertRaises(TypeError):
            allow(Grade(1), Grade(1))
        self.assertFalse(allow(False, Grade(1)))
        self.assertFalse(allow(True, None))

    def test_algebra(self):
        from f12_core import Grade, aggregate, OPS

        for op in OPS:
            a = [aggregate([Grade(i / 100), Grade(0.3)], op).value for i in range(101)]
            self.assertEqual(a, sorted(a))
            self.assertIsNone(aggregate([None, Grade(0)], op))
        self.assertEqual(aggregate([Grade(0.5)] * 3, "luk"), Grade(0))

    def test_edit(self):
        from f12_trial import retention
        from f12_core import rng

        self.assertEqual(retention(123, True), 14)
        self.assertEqual(retention(123, False), 0)
        with self.assertRaises(ValueError):
            rng(1, *range(17))

    def test_observe(self):
        from f12_core import draw, raster, ART, inspect

        rgb = raster(draw(5, ART))
        self.assertTrue(inspect(rgb, 5)[0])
        self.assertFalse(inspect(rgb, 6)[0])


@unittest.skipUnless(importlib.util.find_spec("cv2"), "O1 environment")
class Controls(unittest.TestCase):
    def test_no_implicit_coercion(self):
        from f12_controls import Scalar, Kind, aggregate, decision, Grade

        for k in Kind:
            with self.assertRaises(TypeError):
                aggregate([Scalar(k, 0.8)], "product")
        self.assertEqual(decision(False, None), "veto")
        self.assertEqual(decision(True, None), "missing")
        self.assertEqual(decision(True, (Grade(0.4), Grade(0.6))), "ambiguous")
        self.assertEqual(decision(True, (Grade(0.6), Grade(0.9))), "pass")
        a, b = Grade(0.9), Grade(0.1)
        self.assertEqual(aggregate([aggregate([a, b], "min"), b], "max"), b)
        self.assertEqual(aggregate([a, b], "mean"), Grade(0.5))
