"""Synthetic controller integration, recovery and decision boundaries."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import study
import reuse_report


class StudyTests(unittest.TestCase):
    def test_recovery(self):
        for stage in ("m3.2.1", "m3.2.2"):
            with self.subTest(stage=stage), tempfile.TemporaryDirectory() as tmp, \
                    patch.object(study, "BASE", Path(tmp)), \
                    patch.object(study, "fingerprint", return_value={"exe": 1}) as fp, \
                    patch.object(study, "cells", return_value=[(1,), (2,)]), \
                    patch.object(study, "report", return_value=0), \
                    patch.object(study.subprocess, "check_output") as call:
                call.side_effect = [b"{}", InterruptedError()]
                with self.assertRaises(InterruptedError):
                    study.control(stage, "run")
                self.assertEqual(study.control(stage, "status")["completed"], 1)
                fp.return_value = {"exe": 2}
                with self.assertRaisesRegex(ValueError, "fingerprint"):
                    study.control(stage, "resume")
                fp.return_value = {"exe": 1}
                call.side_effect = [b"{}"]
                result = study.control(stage, "resume")
                self.assertEqual(result["completed"], 2)
                self.assertEqual(call.call_count, 3)
                (Path(result["directory"]) / "2.z").write_bytes(b"bad")
                with self.assertRaisesRegex(ValueError, "corrupt"):
                    study.control(stage, "report")

    def test_gates(self):
        rows = {cell: {name: {"metrics": {"utility": 256 if name == "Shared" else 0}}
                       for name in ("Shared", "Fixed", "Aware", "Static", "Bayes")}
                for cell in study.cells("m3.2.1")}
        self.assertTrue(all(g["verdict"] == "accept" for g in study.summarize(rows).values()))
        rows[32111, "arrival", "full"]["Shared"]["metrics"]["utility"] = 0
        self.assertEqual(study.summarize(rows)["arrival/full"]["verdict"], "inconclusive")
        rows = {cell: {name: dict(ns=[[100 if name == "Fresh" else 90, 110, 90]]*3,
                metrics=dict(correct=1000, wrong=int(name == "Adaptive"), abstain=0,
                             plans=1, candidates=1, admitted=1, structural_hits=0,
                             score_hits=0, differences=0, unsafe_count=0, utility=0))
                for name in ("Fresh", "Exact", "Structure", "Incremental", "Adaptive")}
                for cell in reuse_report.design()}
        gates = reuse_report.summarize(rows)
        self.assertEqual(gates["repeat/8/1/Exact"]["verdict"], "accept")
        self.assertEqual(gates["repeat/8/1/Adaptive"]["verdict"], "reject")
