"""Exercise interruption and corruption without touching scientific runs."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import repair


class Recovery(unittest.TestCase):
    def test_interrupted_development(self):
        stage = "m3.6.1"
        calls = []

        def worker(args, cwd):
            seed = int(args[-1])
            calls.append(seed)
            if len(calls) == 3:
                raise InterruptedError
            return json.dumps(dict(seed=seed, rows=dict(risk=dict(loss=18), eight=dict(loss=20))))

        with tempfile.TemporaryDirectory() as temp, patch.object(repair, "BASE", Path(temp)), \
                patch.object(repair, "fingerprint", return_value={"test": 1}) as fingerprint, \
                patch.object(repair.subprocess, "check_output", side_effect=worker):
            with self.assertRaises(InterruptedError):
                repair.control(stage, "run")
            self.assertEqual(repair.control(stage, "status")["completed"], 2)
            fingerprint.return_value = {"test": 2}
            with self.assertRaisesRegex(ValueError, "fingerprint"):
                repair.control(stage, "resume")
            fingerprint.return_value = {"test": 1}
            result = repair.control(stage, "resume")
            self.assertEqual(result["verdict"], "accept")
            self.assertEqual(calls, [37101, 37102, 37103, 37103, 37104, 37105])
            file = Path(result["directory"]) / "37101.z"
            file.write_bytes((file.parent / "37102.z").read_bytes())
            with self.assertRaises(ValueError):
                repair.control(stage, "report")
