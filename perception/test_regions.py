import unittest
from regions import region, rectify, ground, order, np
from sources import frame, panel
from engine import Engine


class Regions(unittest.TestCase):
    def test_trace(self):
        x = frame(panel())
        p = [[799, 399], [799, 0], [0, 0], [0, 399]]
        r = region(x, p)
        child = rectify(x, r)
        np.testing.assert_allclose(
            np.array(r["forward"]) @ r["inverse"], np.eye(3), atol=1e-6
        )
        self.assertEqual(child.meta["parent_region"], r["id"])
        nested = region(child, p)
        self.assertEqual(nested["parent"], child.meta["id"])
        with self.assertRaises(ValueError):
            rectify(frame(panel()), r)
        with self.assertRaises(ValueError):
            order([[0, 0]] * 4)

    def test_conflict(self):
        x = frame(np.hstack([panel(), panel(16.2, 15.6)]))
        rs = [
            region(x, [[i, 0], [i + 799, 0], [i + 799, 399], [i, 399]])
            for i in [0, 800]
        ]
        with Engine() as e:
            a = ground(e, x, "B above 25 C", proposals=rs)
            self.assertEqual(a["calls"], 4)
            self.assertIsNone(a["answer"])
            self.assertEqual(a["refusal"], "conflicting_observations")
            self.assertTrue(
                ground(e, x, "B above 25 C", manual=rs[0]["polygon"])["answer"]
            )
