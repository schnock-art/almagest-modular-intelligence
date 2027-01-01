# SPDX-License-Identifier: MPL-2.0
import unittest
import tempfile
import json
from pathlib import Path
from night_run import run
from night_gallery import gallery
from night_world import Worker, episode
from night_learn import receive, teach, learn
from night_review import vector


class Tests(unittest.TestCase):
    def test_authority(self):
        with self.assertRaises(ValueError):
            receive(teach([9]), [[1]], [1], [[1]])
        with self.assertRaises(ValueError):
            receive(teach([0]), [[1]], [0], [[1]])

    def test_channels(self):
        with Worker() as w:
            for d in range(3):
                obs, truth, _, columns = episode(w, 31, d, 4, 0)
                self.assertTrue(all(r[columns.index(4)] is None for r in obs["x"]))
                self.assertEqual(learn("directed", **obs, shuffle=1)[0], truth)
                obs, truth, _, _ = episode(w, 32, d, 5, 0)
                self.assertEqual(obs["q"][::2], obs["q"][1::2])
                self.assertNotEqual(truth[::2], truth[1::2])
                self.assertEqual(learn("directed", **obs, shuffle=1)[0], [None] * 64)

    def test_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            gallery(root)
            with self.assertRaises(ValueError):
                run(root, "Resume", "Smoke", 1)
            path = root / "development-000.block"
            stamp = path.stat().st_mtime_ns
            with self.assertRaises(ValueError):
                run(root, "Analyze", "Smoke")
            report = run(root, "Resume", "Smoke")
            self.assertEqual(stamp, path.stat().st_mtime_ns)
            self.assertEqual(report, run(root, "Audit", "Smoke"))
            self.assertEqual(report, run(root, "Analyze", "Smoke"))
            h, r = json.loads(path.read_bytes())
            r["cases"][0]["results"]["directed"][0] = 7
            with self.assertRaises(ValueError):
                vector(r)
            path.write_text(json.dumps([h, r]))
            with self.assertRaises(ValueError):
                run(root, "Analyze", "Smoke")
