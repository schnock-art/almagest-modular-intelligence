# SPDX-License-Identifier: MPL-2.0
import json
import unittest
import numpy as np
import rose_garden as garden
import rose_panel as panel
import rose_models as models
from rose_score import report, examine
from rose_history import pack
from l5_audit import answer


class TestRose(unittest.TestCase):
    def test_study_resume_on_substitutes(self):
        import tempfile
        from unittest.mock import patch
        import rose_run as runner
        from pathlib import Path
        from contextlib import redirect_stdout
        import io

        def substitute(kind):
            return panel.panel("dev" if kind == "dev" else "mock")

        class Dummy:
            def __init__(self, *args):
                self.pin = "test"
                self.frozen = {}

            def load(self, *args):
                return np.zeros((409, 24), "f")

        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(runner, "History", Dummy),
            patch.object(runner, "panel", substitute),
            patch.object(runner, "overlap", return_value={"mock": True}),
            patch.object(runner.Study, "retro", return_value={}),
            patch.object(garden, "challenges", lambda: garden.census(True)),
            redirect_stdout(io.StringIO()),
        ):
            root = Path(tmp)
            study = runner.Study("Study", root / "new", root / "old")
            try:
                study.blocks, study.short, study.epochs = 4, 48, 1
                study.put("regression", {"Comprehensive_held": {"rates": [0]}})
                with self.assertRaises(FileNotFoundError):
                    study.run("Evaluate")
                self.assertFalse(study.exists("opening"))
                for stage in ("Generate", "Verify", "Screen", "Train"):
                    study.run(stage)
                original = runner.examine

                def interrupted(rows, weights):
                    if study.exists("pred-41"):
                        raise InterruptedError
                    return original(rows, weights)

                with (
                    patch.object(runner, "examine", interrupted),
                    self.assertRaises(InterruptedError),
                ):
                    study.run("Evaluate")
                first = study.get("pred-41")
                study.run("Resume")
                self.assertEqual(study.get("pred-41"), first)
                self.assertEqual(len(study.get("summary")["forecast"]), 12)
                (study.path / "42-full.npy").write_bytes(b"damaged")
                with self.assertRaises(ValueError):
                    study.run("Audit")
            finally:
                study.lock.close()

    def test_goal_roles(self):
        rows = list(panel.training(4))
        panel.verify(rows)
        for r in rows:
            self.assertEqual(r["y"], answer(r["doc"]["objects"], r["i"]))
            self.assertEqual(
                sum(x * y for x, y in zip(models.split(r["i"]), (8, 4, 2, 1))), r["i"]
            )
        rows[0]["y"] = "bad"
        with self.assertRaises(ValueError):
            panel.verify(rows)
        for k in range(4):
            self.assertEqual(
                {models.split(i)[k] for i in range(24) if i not in panel.OMIT},
                {models.split(i)[k] for i in range(24)},
            )

    def test_garden(self):
        rows = garden.evaluate(True)
        for r in rows:
            self.assertEqual(r["expected"], r["controls"]["integrated"])
            self.assertEqual(r, json.loads(pack(r)))
        red = garden.goal()
        other = garden.goal(op="forbid")
        for goals in ([red, other], [other, red]):
            self.assertEqual(
                garden.assess(goals, [["blue"] * 4], "now", True)[0], "clarify"
            )
            self.assertEqual(garden.assess(goals, [], "now", True)[0], "abstain")
            self.assertEqual(
                garden.assess(goals, [["red"] * 4], "future", False)[0], "abstain"
            )
        self.assertEqual(garden.simulate(other, ["blue"] * 4), [])
        self.assertEqual(garden.discover("take purple"), [])

    def test_contrasts(self):
        q = "are there no red objects left of the green object"
        for k in range(6):
            text = panel.corrupt(q, k).lower()
            self.assertNotEqual(q, panel.corrupt(q, k))
            for word in ("no", "red", "left", "green"):
                self.assertIn(word, text)
        w = np.zeros((4096, 24), "f")
        w[22, 12] = 1
        a, b = models.compact(w)
        self.assertLess(len(b), len(a))

    def test_answer_interaction(self):
        q = "count red objects left of the green object"
        d = panel.layout("test", 8)
        for variant in ("cross", "bins"):
            ids, features = models.bilinear(q, d, variant)
            self.assertAlmostEqual(float(np.linalg.norm(features)), 1, places=5)
            self.assertLess(max(ids), 256 * (17 if variant == "cross" else 81))
            self.assertEqual(len(ids), len(set(ids)))

    def test_factorial(self):
        rows = list(panel.panel("mock"))
        panel.verify(rows)
        # Deliberately constant classifiers for a known null comparison.
        w = np.zeros((4096, 24), "f")
        weights = {
            k: w
            for k in (
                "standard",
                "comprehensive",
                "full",
                "wide",
                "small",
                "short",
                "repeat",
                "aug",
                "flat",
            )
        }
        weights.update(
            slots=w[:, :9],
            bins=np.zeros((256 * 81, 24), "f"),
            cross=np.zeros((256 * 17, 24), "f"),
        )
        runs = [examine(rows, weights)]
        result = report(rows, runs, "bins", set(map(str, range(10))))
        for k in ("F03", "F04", "F05", "F10", "grammar", "size", "interaction"):
            self.assertEqual(result["effects"][k]["value"], 0)
        runs[0][0]["answers"] = ["wrong"] * 2
        with self.assertRaises(ValueError):
            report(rows, runs, "bins", set(map(str, range(10))))
