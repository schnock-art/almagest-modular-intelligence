"""Controller recovery checks without running any model or timed workload."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import m32


class ControllerTests(unittest.TestCase):
    def test_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            with patch.multiple(m32, BASE=base, HOME=base / "m32"), patch.object(
                m32, "fingerprint", return_value={"binary": "test"}
            ) as fingerprint, patch.object(m32, "measure") as measure:
                def synthetic(*args):
                    if args == ("sweep",):
                        return True
                    n, depth, kind = args
                    return dict(n=n, depth=depth, simple=kind == "simple", useful=False)

                measure.side_effect = [True, synthetic(8, 1, "mixed"), InterruptedError()]
                with self.assertRaises(InterruptedError):
                    m32.control("run")
                self.assertEqual(m32.control("status")["completed"], 1)
                fingerprint.return_value = {"binary": "changed"}
                with self.assertRaisesRegex(ValueError, "fingerprint"):
                    m32.control("resume")
                fingerprint.return_value = {"binary": "test"}
                measure.reset_mock()
                measure.side_effect = synthetic
                result = m32.control("resume")
                self.assertEqual(measure.call_count, 8)  # sweep and seven remaining cells
                self.assertEqual(result["completed"], 8)
                root = Path(result["directory"])
                (root / "mixed-8-1.z").write_bytes(b"corrupt")
                with self.assertRaisesRegex(ValueError, "corrupt"):
                    m32.control("report")
