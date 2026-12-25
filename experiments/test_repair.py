"""Regression tests for repair gates, artifacts, and serial checkpoint integrity."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import repair
from repair_audit import apply_delta, audit, delta


class RepairTests(unittest.TestCase):
    def test_delta_binding_and_reversal(self):
        model = dict(w=[[.1]*5 for _ in range(8)], a=[0.]*9, b=[.1]*9, residual=[0.]*9)
        edited = dict(model, a=[.2]*9)
        edit = delta(model, edited, {"seed": 42})
        self.assertEqual(len(edit["changes"]), 9)
        self.assertEqual(apply_delta(model, edit), edited)
        self.assertEqual(apply_delta(edited, edit, True), model)
        with self.assertRaisesRegex(ValueError, "revision"):
            apply_delta(edited, edit)
        edit["changes"].pop()
        with self.assertRaisesRegex(ValueError, "target revision"):
            apply_delta(model, edit)

    def test_vision_requires_each_seed(self):
        def scores(fp):
            return dict(matched=[fp, 0, 0], matched_tp=256, tp=256, fp=0)
        data = [dict(seed=i, rows={"2": dict(methods=dict(
            original=scores(10), selected=scores(0)))}) for i in range(5)]
        self.assertTrue(audit("m3.4.6", data)[0])
        data[0]["rows"]["2"]["methods"]["original"] = scores(0)
        passed, failed, _ = audit("m3.4.6", data)
        self.assertFalse(passed or failed)
        data[1]["rows"]["2"]["methods"]["selected"]["matched_tp"] = 0
        with self.assertRaisesRegex(ValueError, "recall"):
            audit("m3.4.6", data)

    def test_repair_resume(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(repair, "BASE", Path(tmp)), \
                patch.object(repair, "fingerprint", return_value={"rev": 1}) as fp, \
                patch.object(repair.subprocess, "check_output") as call:
            rows = [repair.encode(dict(seed=i, rows={"healthy": dict(first=[None]*5)}))
                    for i in range(34001, 34006)]
            stage = "m3.4.0"
            call.side_effect = [rows[0], InterruptedError()]
            with self.assertRaises(InterruptedError):
                repair.control(stage, "run")
            self.assertEqual(repair.control(stage, "status")["completed"], 1)
            fp.return_value = {"rev": 2}
            with self.assertRaisesRegex(ValueError, "fingerprint"):
                repair.control(stage, "resume")
            fp.return_value = {"rev": 1}
            call.side_effect = rows[1:]
            result = repair.control(stage, "resume")
            self.assertEqual(result["completed"], 5)
            self.assertEqual(call.call_count, 6)
            (Path(result["directory"]) / "34004.z").write_bytes(b"bad")
            with self.assertRaisesRegex(ValueError, "corrupt"):
                repair.control(stage, "report")
