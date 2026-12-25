"""No external models or study data needed."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import discovery


class DiscoveryTests(unittest.TestCase):
    def test_resume_integrity(self):
        with TemporaryDirectory() as tmp, patch.object(discovery, "BASE", Path(tmp)), \
                patch.object(discovery, "fingerprint", return_value={"v": 1}) as fp, \
                patch.object(discovery.subprocess, "check_output") as call:
            row = discovery.encode(dict(ns=[1, 2, 3], rows={"x": {
                m: dict(net=int(m == "pooled"), violations=0)
                for m in ["pooled", "shared", "fixed"]}}))
            call.side_effect = [row, InterruptedError()]
            stage = "m3.3.0"
            with self.assertRaises(InterruptedError):
                discovery.control(stage, "run")
            self.assertEqual(discovery.control(stage, "status")["completed"], 1)
            fp.return_value = {"v": 2}
            with self.assertRaisesRegex(ValueError, "fingerprint"):
                discovery.control(stage, "resume")
            fp.return_value = {"v": 1}
            call.side_effect = [row]*4
            result = discovery.control(stage, "resume")
            self.assertEqual(result["verdict"], "accept")
            self.assertEqual(call.call_count, 6)
            (Path(result["directory"]) / "33003.z").write_bytes(b"corrupt")
            with self.assertRaisesRegex(ValueError, "corrupt"):
                discovery.control(stage, "report")

    def test_integrated_intersection(self):
        seed = dict(safe=True, cost=dict(original=100, compiler=90, memo=110, auto=81))
        self.assertEqual(discovery.verdict("m3.3", [seed]*5), "accept")
        seed["cost"]["auto"] = 82
        self.assertEqual(discovery.verdict("m3.3", [seed]*5), "inconclusive")
        seed["safe"] = False
        self.assertEqual(discovery.verdict("m3.3", [seed]*5), "reject")
