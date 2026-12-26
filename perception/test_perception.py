import tempfile
import time
import json
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
import numpy as np
from sources import source, frame, panel, record, Latest, publish
from pilot import bundles, video_file
from engine import Engine, QUESTION, representation
from capture import evaluate


class TestVision(unittest.TestCase):
    def test_offline(self):
        with tempfile.TemporaryDirectory() as tmp, Engine() as e:
            root = Path(tmp)
            item = frame(panel())
            tokens, stats = e.extract(item, timed=False)
            self.assertEqual(tokens, e.extract(item)[0])
            self.assertEqual(stats["copy_bytes"], 320000)
            self.assertTrue(all(v == 0 for k, v in stats.items() if k.endswith("_ns")))
            record(item, root)
            r = next(source(root / "replay.jsonl"))
            np.testing.assert_array_equal(item.rgb, r.rgb)
            self.assertEqual(r.meta, item.meta)
            self.assertTrue(e.run(r)["answer"])
            self.assertFalse(e.run(r, "A above 25 C")["answer"])
            self.assertEqual(e.run(r, "read B")["answer"]["value"], 35.6)
            self.assertEqual(
                e.run(r, "Which instrument has the higher reading?")["answer"], "B"
            )
            self.assertAlmostEqual(
                e.run(r, "difference")["answer"]["difference"]["value"], -19.4
            )
            self.assertEqual(e.run(r, "A or B?")["ocr_ns"], 0)
            path = video_file(root, 16.2, 35.6, 3)
            self.assertEqual([x.meta["sequence"] for x in source(path)], [0, 1, 2])
            entry = dict(
                replay="replay.jsonl",
                index=0,
                kind="rendered",
                group="one",
                split="pilot",
                question=QUESTION,
                answer=True,
            )
            manifest = root / "manifest.jsonl"
            manifest.write_text(json.dumps(entry))
            self.assertEqual(evaluate(manifest)[0]["loss"], 0)
            manifest.write_text(
                json.dumps(entry) + "\n" + json.dumps(dict(entry, group="two"))
            )
            with self.assertRaises(ValueError):
                evaluate(manifest)
            next(root.glob("*.png")).write_bytes(b"altered")
            with self.assertRaisesRegex(ValueError, "mismatch"):
                next(source(root / "replay.jsonl"))

    def test_compatibility(self):
        with Engine() as e:
            x = frame(panel())
            results = bundles(e, x)
            self.assertTrue(all(not v["rgb"] for v in results.values()))
            self.assertEqual(
                [k for k, v in results.items() if not v["fusion"]], ["valid"]
            )
            tokens, _ = e.extract(x)
            self.assertEqual(
                e.join(frame(panel()), QUESTION, tokens)["refusal"], "frame_mismatch"
            )
            self.assertEqual(
                e.join(x, QUESTION, tokens, stale=True)["refusal"], "stale_observation"
            )
            self.assertFalse(e.join(x, QUESTION, tokens, reuse=True)["cached"])
            self.assertTrue(e.join(x, QUESTION, tokens, reuse=True)["cached"])
            self.assertFalse(
                e.join(frame(panel(), revision=2), QUESTION, [], reuse=True, plan=True)[
                    "cached"
                ]
            )
            self.assertFalse(
                e.rpc(dict(compare=[representation(), representation(True)]))[
                    "compatible"
                ]
            )
            self.assertEqual(
                e.join(x, QUESTION, [tokens[1]] * 2)["refusal"], "conflicting_labels"
            )
            for t in tokens:
                t["confidence"] = 0
            self.assertIsNone(e.join(x, QUESTION, tokens)["answer"])

    def test_disconnect(self):
        cam = Mock()
        cam.isOpened.return_value = True
        cam.read.side_effect = [(True, panel()), (False, None), (True, panel()[:200])]
        with patch("sources.cv.VideoCapture", return_value=cam):
            it = source("", camera=0)
            first = next(it)
            with self.assertRaises(IOError):
                next(it)
            cam.release.assert_called_once()
            second = next(source("", revision=2, camera=0))
            self.assertNotEqual(first.meta["size"], second.meta["size"])
            self.assertFalse(publish(first, {"source": first.meta["id"]}, 1, 2, 1, 100))
            self.assertFalse(
                publish(second, {"source": first.meta["id"]}, 2, 2, 1, 100)
            )

    def test_bounded(self):
        q = Latest()
        for i in range(1000):
            q.put(i)
        self.assertEqual(q.dropped, 999)
        self.assertEqual(q.take(), 999)
        self.assertIsNone(q.take())

    def test_session(self):
        from desktop import Session

        s = Session(1, "synthetic", None, (800, 400), 30, 10, QUESTION, "typed")
        s.launch()
        end = time.monotonic() + 10
        while not s.done and time.monotonic() < end:
            time.sleep(0.02)
        self.assertIsNone(s.error)
        self.assertTrue(s.released.is_set())
        self.assertTrue(s.results.take()[2]["answer"])


class TestReplayChanges(unittest.TestCase):
    def test_reconnect_revision(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "replay.jsonl"
            record(frame(panel(), stream="cam"), tmp)
            with path.open("a") as f:
                print(json.dumps({"event": "disconnect", "stream": "cam"}), file=f)
            record(frame(panel()[:200], stream="cam", revision=2), tmp)
            self.assertEqual([x.meta["revision"] for x in source(path)], [1, 2])
            rows = path.read_text().splitlines()
            path.write_text("\n".join(rows[:2] + rows[:1]))
            with self.assertRaisesRegex(ValueError, "newer revision"):
                list(source(path))
