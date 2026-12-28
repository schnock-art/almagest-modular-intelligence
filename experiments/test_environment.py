import importlib.util, unittest
from pathlib import Path


@unittest.skipUnless(
    importlib.util.find_spec("cv2")
    and (Path(__file__).resolve().parents[1] / "target/o1-lib").exists(),
    "M4 studio",
)
class Environment(unittest.TestCase):
    def test_sufficiency(self):
        from env_lab import task
        from env_trial import decide

        for domain in ("art", "measure"):
            t = task(domain, "relative", 1)
            d = decide(t, (12, 1), [1] * 6, "active", 1)
            self.assertEqual([q["test"] for q in d["tests"]], ["span"])
            self.assertEqual(len(d["compatible"]), 3)

    def test_indistinguishable(self):
        from env_trial import batch

        for domain in ("art", "measure"):
            rows = batch(domain, 1, [1] * 6, "active", False)
            self.assertEqual(
                rows[0]["decision"]["action"], rows[4]["decision"]["action"]
            )
            self.assertTrue(rows[0]["result"]["ok"])
            self.assertFalse(rows[4]["result"]["ok"])

    def test_conflict(self):
        from env_policy import resolve
        from env_lab import task

        d = resolve(task("measure", "absolute", 3), [1] * 6, "active", lambda q: 999)
        self.assertIsNone(d["action"])
        self.assertFalse(d["compatible"])

    def test_restore(self):
        from env_trial import developmental

        d = developmental("measure", 67)
        self.assertEqual(d["stable"], d["restore"])

    def test_passive(self):
        from env_policy import resolve
        from env_lab import task

        def forbidden(q):
            self.fail("unrequested evidence")

        d = resolve(task("art", "absolute", 1), [1] * 6, "passive", forbidden)
        self.assertEqual(len(d["compatible"]), 6)
