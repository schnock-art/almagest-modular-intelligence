import importlib.util, unittest
from pathlib import Path


@unittest.skipUnless(
    importlib.util.find_spec("cv2")
    and (Path(__file__).resolve().parents[1] / "target/o1-lib").exists(),
    "M4 studio",
)
class Persistence(unittest.TestCase):
    def test_streams(self):
        from b31_world import stream, trajectory
        from b31_policy import schedule

        self.assertNotEqual(
            stream(17, "agent").random(), stream(17, "delivery").random()
        )
        first = trajectory("measure", "drift", 17, 128)
        schedule("random10", 128, 17)
        self.assertEqual(first, trajectory("measure", "drift", 17, 128))

    def test_budget(self):
        from b31_policy import schedule, RATES

        for r in RATES:
            for name in ("period", "random"):
                x = schedule(name + str(r), 512, 20)
                self.assertEqual(len(x), round(512 * r / 100))
                self.assertTrue(x <= set(range(512)))

    def test_consumers(self):
        from b31_world import table, patch

        for state in range(4):
            self.assertEqual(patch(state), state)
            for a in range(4):
                self.assertEqual(table(a, state), a == state)

    def test_missing(self):
        from b31_policy import Agent

        a = Agent("art", "adaptive", 512, 19)
        a.update(1, [1, 1, 1])
        self.assertEqual(len(a.trail), 1)
        a.update(2, [])
        self.assertEqual(a.last, 1)
        self.assertEqual(a.action, 1)

    def test_delivery_blind(self):
        from b31_trial import play, trajectory

        x = trajectory("art", "abrupt", 17, 128)

        def run():
            return play("art", x, "adaptive", 5, [0.8] * 4)["actions"]

        before = run()
        for t in x:
            t["end"] = (t["end"] + 1) % 4
        self.assertEqual(run(), before)
