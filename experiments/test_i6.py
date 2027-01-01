# SPDX-License-Identifier: MPL-2.0
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from i6_run import run, Worker, job, stable, execute
from i6_audit import audit
from i6_gallery import gallery


class Laboratory(unittest.TestCase):
    def test_mock_failure(self):
        with patch.object(Worker, "run", side_effect=ValueError("simulation failure")):
            with self.assertRaisesRegex(ValueError, "simulation failure"):
                execute(Worker(), 0, [])

    def test_trace(self):
        jobs = [
            job(773 + d, d, p, 12, m, source=source, trace=True)
            for d in range(4)
            for p in range(15)
            for m in ("ami", "disagree")
            for source in ("sensor", "self")
        ]
        with Worker() as w:
            rows = w.run(jobs)
            self.assertEqual(stable(rows), stable(w.run(jobs[::-1])[::-1]))
        for j, r in zip(jobs, rows, strict=True):
            audit(j, r)
            self.assertFalse(j["source"] == "self" and r["recovered"])
        rows[0]["steps"][0]["independent"] += 1
        with self.assertRaises(ValueError):
            audit(jobs[0], rows[0])

    def test_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaisesRegex(ValueError, "interruption"):
                run(root, "Resume", "Smoke", stop=1)
            path = root / "development-000.block"
            before = path.read_bytes()
            with self.assertRaisesRegex(ValueError, "incomplete"):
                run(root, "Analyze", "Smoke")
            run(root, "Resume", "Smoke")
            self.assertEqual(path.read_bytes(), before)
            run(root, "Analyze", "Smoke")
            h, b = json.loads(before)
            b["rows"][0]["recovered"] = not b["rows"][0]["recovered"]
            path.write_text(json.dumps([h, b]))
            with self.assertRaisesRegex(ValueError, "block drift"):
                run(root, "Audit", "Smoke")

    def test_structure(self):
        import random
        from i6_structure import observe, model

        r = random.Random(987)
        for d in range(4):
            for k in range(1, 10):
                for _ in range(25):
                    x = [r.randrange(10) for _ in range(12)]
                    self.assertEqual(observe(d, k, x), model(d, k, x))

    def test_gallery(self):
        with tempfile.TemporaryDirectory() as tmp:
            rows = gallery(Path(tmp))
            self.assertEqual(len(rows), 9)
            self.assertFalse(any(r["recovered"] for r in rows[3:]))
            self.assertTrue(all(r["linden"] == r["correct"] for r in rows))
            self.assertNotIn(
                "PAYLOAD", (Path(tmp) / "XXXIII.html").read_text(encoding="utf8")
            )
