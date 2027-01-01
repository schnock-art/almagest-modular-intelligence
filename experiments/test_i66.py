# SPDX-License-Identifier: MPL-2.0
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
from i66_run import run, pack, Worker, block, reduce_panel
from i66_life import lineage, decode, blind, course, encode
from i66_gallery import verified_history
from i66_search import landscape, trial


class Garden(unittest.TestCase):
    def test_closed_wire(self):
        for invalid in (
            [[], [[2, 0, 0, 0]], []],
            [[], [[0, 0, 0, "call"]], []],
            [[[0, 0, 1, 0, False]], [], []],
            [[], [], [], []],
        ):
            with self.assertRaises(ValueError):
                decode(encode(invalid), "rich", 1)

    def test_disagreement(self):
        xs, rules = landscape(389, 1, False)
        target = rules[0][0]

        def read(i):
            return target >> i & 1

        for m in ("split", "gain", "look", "purpose"):
            h, hist, _, _ = trial(23, xs, rules, read, m, {}, 8, 10)
            self.assertTrue(all(h >> i & 1 == y for i, y in hist.items()))
            self.assertLessEqual(len(hist), 10)
        # Duplicate hypotheses can agree without identity.
        for stop, n in (("goal", 0), ("unique", 4)):
            self.assertEqual(
                len(trial(3, xs, rules[:1] * 2, read, "split", {}, 1, 4, stop)[1]), n
            )

    def test_lineage(self):
        for d in range(4):
            for p in ("archive", "rich", "persistent", "loss", "conclusion"):
                history = verified_history(45, d, p)
                self.assertTrue(all(len(h["local"]) == 2 for h in history))
                if p == "loss":
                    self.assertFalse(history[4]["received"])
                if p == "rich":
                    self.assertLessEqual(max(h["wire"] for h in history), 1024)
                    self.assertGreater(history[-1]["live"], 0)
            _, a = lineage(45, d, "return", "none", trace=True)
            self.assertEqual(
                [x["local"] for x in a], [x for _, x, _ in course(45, d, "return", 16)]
            )
            self.assertFalse(any(x["received"] for x in a))
        self.assertEqual(blind(123)["complement.errors"], 64)

    def test_estimation(self):
        with Worker() as w:
            rows = block(712, w)
        result = reduce_panel([rows] * 4, False)
        pack(result)
        self.assertEqual(result["forecast"]["F01"]["denominator"], 16)
        self.assertEqual(len(result["forecast"]["F04"]["interval"]), 2)

    def test_two_mock_panels(self):
        from audit_i66 import verify

        with TemporaryDirectory() as tmp, patch.dict("i66_run.SIZES", {"Mock": 2}):
            root = Path(tmp) / "Mock"
            root.mkdir()
            run(root, "Resume", "Mock")
            verify(root)

    def test_interruption(self):
        with TemporaryDirectory() as tmp, patch.dict("i66_run.SIZES", {"Smoke": 2}):
            root = Path(tmp)
            with patch.object(Worker, "run", side_effect=ValueError("mock")):
                with self.assertRaisesRegex(ValueError, "mock"):
                    run(root, "Resume", "Smoke")
            with self.assertRaises(InterruptedError):
                run(root, "Resume", "Smoke", 1)
            first = root / "engineering-0000.block"
            original = first.read_bytes()
            with self.assertRaisesRegex(ValueError, "incomplete"):
                run(root, "Analyze", "Smoke")
            run(root, "Resume", "Smoke")
            self.assertEqual(original, first.read_bytes())
            run(root, "Analyze", "Smoke")
            (root / "summary.json").write_bytes(b"bad")
            with self.assertRaisesRegex(ValueError, "drift"):
                run(root, "Analyze", "Smoke")
