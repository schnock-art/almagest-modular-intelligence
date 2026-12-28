import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import o1_ports as p


class PortTests(unittest.TestCase):
    def test_consequence(self):
        from l3_interaction import example, request

        state = example()
        self.assertEqual(request(state, "local", "count")["status"], "agreement")
        self.assertEqual(request(state, "local", "ids")["status"], "clarify")

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name).resolve()
        mock = patch.object(p, "HOME", home)
        mock.start()
        self.addCleanup(mock.stop)

    def test_envelope(self):
        for name in (
            "../a.svg",
            "C:/a.svg",
            "a.cmd",
            "con.txt",
            "/a.json",
            "a.csv.exe",
            "a:stream",
            "a\\b.json",
        ):
            with self.assertRaises(ValueError):
                p.permit(name, 1)
        t = p.permit("file.csv", 1)
        with self.assertRaises(ValueError):
            p.publish(t, b"x", lambda: 2)
        with self.assertRaises(ValueError):
            p.publish(("old", "file.csv", 1), b"x", lambda: 1)
        with self.assertRaises(ValueError):
            p.publish(t, b"x" * 65537, lambda: 1)
        with patch.dict(p.MANIFEST, implementation=2):
            with self.assertRaises(ValueError):
                p.publish(t, b"x", lambda: 1)
        with patch.object(os, "fsync", side_effect=OSError):
            with self.assertRaises(OSError):
                p.publish(t, b"x", lambda: 1)
        self.assertEqual(list(p.HOME.iterdir()), [])
        revisions = iter([1, 2])
        with self.assertRaises(ValueError):
            p.publish(t, b"x", lambda: next(revisions))
        p.publish(t, b"original", lambda: 1)
        with self.assertRaises(FileExistsError):
            p.publish(t, b"other", lambda: 1)
        self.assertEqual((p.HOME / "file.csv").read_bytes(), b"original")

    def test_qualifiers(self):
        d = p.result("panel")
        d["rows"][0]["id"] = "=1+1"
        for status in ("resolved", "unknown", "clarify", "refused"):
            d.update(status=status, alternatives=["A", "B"])
            b = p.direct(d, "csv")
            self.assertTrue(p.consume(b, "csv", d))
            self.assertFalse(p.consume(b.replace(b"16150", b"16151"), "csv", d))
            self.assertFalse(p.consume(b.replace(b"mC", b"F"), "csv", d))
            self.assertFalse(p.consume(b.replace(b"j:", b"="), "csv", d))
        self.assertFalse(p.plan("panel", "svg"))
        self.assertFalse(p.plan("panel", "json", "cache", p.plan("panel", "csv")))

    def test_art(self):
        if not (p.ROOT / "target/o1-lib").exists():
            self.skipTest("optional rasterizer")
        try:
            import cv2  # noqa: F401
        except ImportError:
            self.skipTest("run in M4 environment")
        from o1_art import construct, mark, observe, parse, perturb, raster, svg
        from o1_judge import score

        g = parse("Draw five red circles inside a blue square without overlapping.")
        for mode in ("solve", "authored", "compose"):
            b = svg(construct(g, mode))
            self.assertTrue(score(g, b, raster(b)))
        with self.assertRaises(ValueError):
            construct(("square", 5, 90))
        with self.assertRaises(ValueError):
            parse("Draw some circles")
        with self.assertRaises(ValueError):
            svg([mark("line", [1, 2, 3, 4], "url(x)")])
        b = svg(perturb(construct(g), "stroke"))
        self.assertFalse(score(g, b, raster(b)))
        self.assertTrue(any(p[2] > 30 for p in observe(raster(b))))
