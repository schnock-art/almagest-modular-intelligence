# SPDX-License-Identifier: MPL-2.0
import json, unittest, tempfile, io, sqlite3
from pathlib import Path
from unittest.mock import patch
from contextlib import contextmanager, redirect_stdout
from b2_model import checked_result, RepeatAbort
from b2_store import Store, Damage
from b21_run import main, lease
from b21_tasks import task, assess, fingerprints, WEIGHTS


class Campaign(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.p = Path(tmp.name)
        self.calls = []
        self.pause_at = None
        self.failures = 0
        self.invalid = False
        self.abort_at = None

        @contextmanager
        def mocked(p, m):
            def call(req):
                if self.failures:
                    self.failures -= 1
                    raise OSError("unavailable")
                self.calls.append(req)
                if len(self.calls) == self.abort_at:
                    return checked_result(
                        dict(
                            ns=123,
                            model="pin",
                            vram=1,
                            error="prediction aborted, token repeat limit reached",
                        ),
                        "pin",
                    )
                if len(self.calls) == self.pause_at:
                    (p / "pause.request").touch()
                text = req["prompt"].split("request: ")[1].split(". Preserve")[0]
                return dict(
                    ns=100000,
                    response="["
                    if self.invalid
                    else json.dumps([text] * req["schema"]["maxItems"]),
                    done_reason="stop",
                )

            yield call

        stub = patch("b2_generate.worker", mocked)
        stub.start()
        self.addCleanup(stub.stop)

    def launch(self, *args):
        with redirect_stdout(io.StringIO()):
            main(["--root", str(self.p), *args])
        return json.loads((self.p / "summary.json").read_text())["progress"]

    def test_resume(self):
        self.pause_at = 3
        a = self.launch("--maximum", "175")
        self.assertEqual(a["state"], "paused")
        b = self.launch("--resume")
        self.assertEqual(b["raw"], 175)
        self.assertEqual(b["verified"], 175)
        self.assertLess(b["unique_verified"], 175)
        self.assertEqual(
            len(set(json.dumps(r, sort_keys=True) for r in self.calls)), len(self.calls)
        )
        n = len(self.calls)
        self.launch("--offline")
        self.assertEqual(len(self.calls), n)
        self.assertRaises(ValueError, self.launch, "--resume", "--maximum", "12")
        self.assertTrue((self.p / "family-statistics.csv").is_file())
        self.assertNotIn("prompt", (self.p / "summary.json").read_text())

    def test_malformed(self):
        self.invalid = True
        d = self.launch("--maximum", "7")
        self.assertEqual(d["unassessed"], 7)
        s = Store(self.p)
        s.db.execute("update nodes set body=x'00' where kind='raw'")
        s.close()
        self.assertRaises(Damage, self.launch, "--offline")

    def test_crash_after_commit(self):
        with patch("b21_run.Summary.add", side_effect=KeyboardInterrupt):
            self.launch("--maximum", "1")
        d = self.launch("--resume")
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(d["cache"]["reused"], 1)

    def test_storage(self):
        self.assertEqual(self.launch("--storage", "4000")["state"], "storage-limit")
        self.assertEqual(len(self.calls), 0)

    def test_time(self):
        with patch("b21_run.time.monotonic", side_effect=range(0, 1000, 10)):
            self.assertEqual(self.launch("--seconds", "1")["state"], "time-limit")
        self.assertEqual(len(self.calls), 0)

    def test_lease(self):
        with lease(self.p):
            self.assertRaises(sqlite3.OperationalError, self.launch, "--maximum", "2")

    def test_retry(self):
        self.failures = 1
        with patch("b21_run.time.sleep"):
            self.assertEqual(self.launch("--maximum", "1")["cache"]["retries"], 1)

    def test_pairs(self):
        for f in WEIGHTS:
            a, b = [task(f, n, 5521) for n in (0, 1)]
            self.assertNotEqual(a["answer"], b["answer"])
            self.assertNotEqual(
                fingerprints(a, "similar")[1], fingerprints(b, "similar")[1]
            )
            for form in a["forms"]:
                self.assertEqual(assess(a, form)[0], "verified")
            self.assertNotEqual(assess(a, b["forms"][0])[0], "verified")

    def test_partial(self):
        result = self.launch("--maximum", "2")
        self.assertEqual(result["raw"], 2)
        self.assertEqual(len(self.calls), 2)

    def test_unrelated_directory(self):
        (self.p / "keep.txt").touch()
        self.assertRaises(ValueError, self.launch, "--maximum", "1")
        self.assertFalse((self.p / "library.sqlite3").exists())

    def test_retry_limit(self):
        self.failures = 4
        with patch("b21_run.time.sleep"):
            self.assertRaises(RuntimeError, self.launch, "--maximum", "1")
        self.assertEqual(self.failures, 1)
        self.assertEqual(
            json.loads((self.p / "summary.json").read_text())["progress"]["state"],
            "failed",
        )

    def test_repeat_abort(self):
        self.abort_at = 16
        result = self.launch("--maximum", "41")
        self.assertEqual(result["raw"], 41)
        self.assertEqual(result["unassessed"], 4)
        self.assertEqual(len(self.calls), 17)
        self.assertEqual(self.launch("--offline")["unassessed"], 4)
        self.assertEqual(len(self.calls), 17)
        self.assertEqual(
            json.loads((self.p / "generation-costs.json").read_text())["worker"][
                "repeat_aborts"
            ],
            1,
        )

    def test_abort_checks_placement(self):
        for vram, model, error in [
            (0, "pin", "prediction aborted, token repeat limit reached"),
            (1, "wrong", "prediction aborted, token repeat limit reached"),
            (1, "pin", "connection failed"),
        ]:
            with self.assertRaises(RuntimeError) as caught:
                checked_result(dict(vram=vram, model=model, error=error), "pin")
            self.assertNotIsInstance(caught.exception, RepeatAbort)
