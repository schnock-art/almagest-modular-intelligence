# SPDX-License-Identifier: MPL-2.0
import unittest
import l5_data as d
from l5_model import fit
import numpy as np


class Controls(unittest.TestCase):
    def test_recovery_and_seals(self):
        import tempfile
        from pathlib import Path
        from l5 import Run

        with tempfile.TemporaryDirectory() as root:
            run = Run("Smoke", "Smoke", root, 1024, 512)
            try:
                with self.assertRaises(FileNotFoundError):
                    run.run("Evaluate")
                run.run("Smoke")
                before = run.read("summary")
                self.assertEqual(before["overlap"]["exact"], 48)
                self.assertEqual(len(before["measurements"]), 12)
                self.assertIsNone(before["measurements"]["F12"])
                run.run("Smoke")
                self.assertEqual(before, run.read("summary"))
                model = Path(root) / "Smoke" / "31-typed.npy"
                model.write_bytes(b"truncated")
                with self.assertRaises(ValueError):
                    run.run("Audit")
            finally:
                run.lock.close()

    def test_auditor(self):
        from l5_audit import answer

        for row in d.rows("dev", 2):
            self.assertEqual(answer(row["doc"]["objects"], row["i"]), row["y"])
            self.assertEqual(
                answer(row["doc"]["objects"], row["i"], True),
                d.oracle(row["i"], d.reflect(row["doc"]))[1],
            )

    def test_semantics(self):
        records = list(d.rows("train", 4))
        d.verify(records)
        self.assertEqual(len(set(r["q"] for r in records)), 96)
        for i in range(24):
            self.assertEqual(d.baseline(d.render(i, d.TRAIN[0]), False), i)
        for i in range(8):
            q = d.render(i, d.TRAIN[2])
            self.assertIsNone(d.baseline(q, False))
            self.assertEqual(d.baseline(q, True), i)
        records[0]["y"] = "invalid"
        with self.assertRaises(ValueError):
            d.verify(records)

    def test_abstain(self):
        doc = d.scene("test", 8)
        q = d.render(0, d.TRAIN[0])
        for suffix in d.GUARDS:
            self.assertIsNone(d.execute(0, doc, q + suffix))
        doc["objects"][1]["color"] = "green"
        self.assertIsNone(d.execute(0, doc, q))
        del doc["objects"][0]["color"]
        self.assertIsNone(d.execute(0, doc, q))

    def test_seed(self):
        rows = list(d.rows("train", 1))

        def train():
            return fit(rows, list(d.rows("dev", 1)), 409, 17, 1, "typed")[0]

        np.testing.assert_array_equal(train(), train())
