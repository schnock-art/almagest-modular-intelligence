# SPDX-License-Identifier: MPL-2.0
import contextlib
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from run_round041 import main
import l5d1_run


class TestOperator(unittest.TestCase):
    def test_interruption(self):
        with (
            tempfile.TemporaryDirectory() as d,
            patch.dict(os.environ, LOCALAPPDATA=d),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            write = l5d1_run.seal

            def interrupt(p, x):
                if p.name == "Primary-2.json":
                    p.with_suffix(".part").write_bytes(b"partial")
                    raise InterruptedError
                write(p, x)

            with (
                patch.object(l5d1_run, "seal", interrupt),
                self.assertRaises(InterruptedError),
            ):
                main("Resume", "Smoke")
            p = next(Path(d).rglob("Primary-1.json"))
            original = p.read_bytes()
            for mode in ("Resume", "Analyze", "Audit"):
                main(mode, "Smoke")
            self.assertEqual(original, p.read_bytes())
            p.write_bytes(b"invalid")
            with self.assertRaises(ValueError):
                main("Audit", "Smoke")
