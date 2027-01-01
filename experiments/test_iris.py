# SPDX-License-Identifier: MPL-2.0
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
from pathlib import Path
from iris_run import Study
from iris_world import catalog, check, DIMS, held, inverse, lessons, worlds, verify
from iris_ambiguity import investigate, reply_to, options
from iris_learn import repair


class Tests(unittest.TestCase):
    def test_crossing(self):
        for size in DIMS:
            training = set(g for _, g, _ in lessons(size))
            self.assertEqual(size, len(set(catalog(size))))
            for g in catalog(size):
                self.assertEqual(inverse(inverse(g)), g)
                self.assertNotEqual(held(g), g in training)
                verify(g, worlds("unit"))

    def test_role_and_binding(self):
        g = (0, 0, 0, 0, 0)
        docs = worlds("evidence")
        for j, d in enumerate(docs):
            d["objects"] = d["objects"][:3]
            for o, c, x in zip(
                d["objects"], ["red", "green", "red"], [-1, 0, 1 if not j else -2]
            ):
                o.update(color=c, x=x)
        pair = [g, inverse(g)]
        self.assertEqual(investigate(pair, 2, True, docs, "now")[0], "preview")
        self.assertEqual(investigate(pair, 2, True, docs, "paired")[0], "clarify")
        self.assertEqual(investigate(pair[:1], 2, True, docs, "now")[0], "abstain")
        self.assertEqual(reply_to("the left please", 3, pair), g)
        for text in (
            "cancel left",
            "left or right",
            "not left",
            "neither",
            "stop",
            "left unless protected",
            "left 3",
        ):
            self.assertIsNone(reply_to(text, 3, pair))
        docs[0]["objects"][0]["color"] = "green"
        self.assertEqual(investigate(pair, 2, True, docs, "now")[0], "abstain")

    def test_guards(self):
        for suffix in [
            " cancel",
            " except blue",
            " in cm",
            " no permission",
            " 5",
            " protected",
        ]:
            self.assertFalse(options("count red objects left of the green" + suffix)[1])
        self.assertIn("not", repair("not rde"))
        with self.assertRaises(ValueError):
            check(False, "bad")

    def test_smoke_recovery(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            root = Path(tmp)
            s = Study("Smoke", root)
            try:
                with self.assertRaises(FileNotFoundError):
                    s.run("Evaluate")
                with patch("iris_run.run", side_effect=InterruptedError):
                    with self.assertRaises(InterruptedError):
                        s.run("Smoke")
                self.assertTrue(s.file("opening").exists())
                s.run("Resume")
                first = s.read("summary")
                self.assertEqual(len(first["values"]), 12)
                s.run("Analyze")
                self.assertEqual(s.read("summary"), first)
                s.file("51-24.npy").write_bytes(b"bad")
                with self.assertRaises(ValueError):
                    s.run("Audit")
            finally:
                s.lock.close()
