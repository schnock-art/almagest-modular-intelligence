import unittest, importlib.util
from pathlib import Path


@unittest.skipUnless(
    importlib.util.find_spec("cv2")
    and (Path(__file__).resolve().parents[1] / "target/o1-lib").exists(),
    "M4 studio",
)
class Development(unittest.TestCase):
    def test_compatibility(self):
        import d32_trial as t

        a = t.Agent("art", "adaptive", 10, 1)
        b = t.Agent("measure", "adaptive", 10, 1)
        r = t.snapshot(a, "test")
        with self.assertRaises(ValueError):
            t.install(b, r)
        r[0][3] = 99
        with self.assertRaises(ValueError):
            t.install(a, r)
        self.assertEqual(a.events, 1)

    def test_clock(self):
        import d32_trial as t

        a = t.replay("art", {0: [1], 10: [], 100: [1]}, (2, 128))
        self.assertEqual(a.events, 1.96)
        self.assertEqual(a.exposure, 0.98 * 128 + 100)
        self.assertEqual(a.last, 100)

    def test_reconstruction(self):
        import d32_trial as t

        tape = {0: [0], 2: [1], 5: [1]}
        x = t.replay("art", tape, (0, 128))
        y = t.replay("art", tape, (50, 128))
        old = x.action, x.last
        t.install(x, t.snapshot(y, "donor"), "counts")
        self.assertEqual((x.action, x.last), old)
        self.assertEqual(x.risk(), y.risk())
        self.assertEqual(t.replay("art", tape).events, 1.98 * 0.98)

    def test_no_truth_channel(self):
        import d32_trial as t

        data = t.trajectory("art", "stable", 712000, 512)

        def play():
            return t.run(t.Agent("art", "adaptive", 512, 712001), data, [0.7] * 4)

        x, tape = play()
        for row in data:
            row.update(end=3, h=3)
        y, other = play()
        self.assertEqual(tape, other)
        self.assertEqual(x["state"], y["state"])
        self.assertNotEqual(x["whole"]["success"], y["whole"]["success"])
