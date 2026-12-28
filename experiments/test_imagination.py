import unittest, importlib.util
from pathlib import Path
from unittest.mock import patch


@unittest.skipUnless(
    importlib.util.find_spec("cv2")
    and (Path(__file__).resolve().parents[1] / "target/o1-lib").exists(),
    "M4 studio",
)
class Studio(unittest.TestCase):
    def test_bounds(self):
        from i_studio import brief, imagine

        for k, n in [("gasket", 4), ("tiles", 0), ("mirror", 9), ("wheel", 999)]:
            with self.assertRaises(ValueError):
                brief(k, n, 1)
        with self.assertRaises(ValueError):
            imagine(brief("wheel", 9, 100), 16)

    def test_hypothesis(self):
        from i_studio import brief, imagine

        with patch("i_studio.publish", side_effect=AssertionError):
            a, b = [imagine(brief("wheel", 9, 100)) for _ in range(2)]
        self.assertEqual(a["support"], 0)
        self.assertEqual(
            [p["sha"] for p in a["predictions"]], [p["sha"] for p in b["predictions"]]
        )
        self.assertEqual(len(set(p["root"] for p in a["predictions"])), 1)

    def test_consumer(self):
        from i_studio import brief, pool, svg, build, GOLD, cached
        from i_consumer import judge

        g = brief("wheel", 9, 100)
        c = dict(pool(g)[0], ink=GOLD, front=True, radius=7)
        self.assertTrue(judge(g, svg(build(g, c)))["valid"])
        for change in [dict(front=False), dict(offset=5), dict(radius=1)]:
            self.assertFalse(judge(g, svg(build(g, dict(c, **change))))["valid"])
        self.assertNotEqual(cached("wheel", 9), cached("wheel", 7))

    def test_historical(self):
        from o1_art import construct, perturb, raster, observe, repair, svg
        from o1_judge import score

        for k in ("row", "column"):
            g = (k, 6, 6)
            s = perturb(construct(g), "stroke")
            b = svg(repair(g, s, observe(raster(svg(s))), "combined"))
            self.assertFalse(score(g, b, raster(b)))
