import unittest, importlib.util
from pathlib import Path


@unittest.skipUnless(
    importlib.util.find_spec("cv2")
    and (Path(__file__).resolve().parents[1] / "target/o1-lib").exists(),
    "M4 studio",
)
class Calibration(unittest.TestCase):
    def test_original(self):
        from j_garden import goal, proposals, frozen
        import i_probe
        from unittest.mock import patch

        for seed in range(30):
            g = goal(seed, "plain", "native")
            with patch.object(i_probe, "send", side_effect=lambda g, b: ("test", b)):
                assert i_probe.analytic(g)["index"] == frozen(g, list(proposals(g, 8)))
            self.assertEqual(list(proposals(g, 8)), list(proposals(g))[:8])

    def test_restoration(self):
        from j_policy import train, prob, allocate
        from j_garden import goal, preview, proposals

        g = goal(100, "wave", "native")
        p = preview(g, next(proposals(g)))
        sample = (g, p, True)
        with self.assertRaises(ValueError):
            train([sample, sample])
        prior = prob({}, p)
        model = train([sample])["broad"]
        self.assertGreater(prob(model, p), prior)
        self.assertEqual(prob({}, p), prior)
        self.assertLessEqual(allocate(g, model, "adaptive")[0]["n"], 8)
        with self.assertRaises(ValueError):
            list(proposals(g, 64))

    def test_hidden(self):
        from j_garden import goal, preview, proposals

        g = goal(102, "wave", "shift")
        c = next(proposals(g))
        a = preview(g, c)
        b = preview(dict(g, condition="native"), c)
        self.assertEqual(a["observables"], b["observables"])
        self.assertTrue(a["hypothetical"])
