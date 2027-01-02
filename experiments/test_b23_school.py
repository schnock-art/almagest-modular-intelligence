# SPDX-License-Identifier: MPL-2.0
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

if __package__:
    from . import b23_school as school
else:
    import b23_school as school


def fake(path, timeout, body):
    i = body["options"]["seed"] - 230000
    t = school.task(i)
    chosen = t["value"]
    word = {
        "ordinal": "first" if chosen == t["options"][0] else "second",
        "exclude": next(x for x in t["options"] if x != chosen),
    }.get(t["operation"], chosen)
    lines = [f"{word} sample{i}_{j}" for j in range(5)]
    return {"done": True, "response": json.dumps({"replies": lines})}


class SchoolTests(unittest.TestCase):
    def test_pilot(self):
        with (
            tempfile.TemporaryDirectory() as name,
            patch.object(school, "request", side_effect=fake) as call,
        ):
            root = Path(name)
            path = root / "test.sqlite"
            db = school.connect(path, "mock")
            deadline = time.monotonic() + 60
            school.run(db, root, (2, 1), deadline)
            self.assertFalse(school.gate(db))
            school.run(db, root, school.PILOT, 0)
            self.assertEqual(call.call_count, 3)
            db.close()
            db = school.connect(path, "mock")
            school.run(db, root, school.PILOT, deadline)
            self.assertTrue(school.gate(db))
            school.run(db, root, school.PILOT, deadline)
            self.assertEqual(call.call_count, 1000)
            self.assertEqual(
                sum(school.stats(db, m, 800)["requested"] for m in school.MODELS), 5000
            )
            db.execute("UPDATE calls SET raw='{}' WHERE model=?", (school.MODELS[0],))
            self.assertFalse(school.gate(db))
            db.close()
            with self.assertRaises(RuntimeError):
                school.connect(path, "changed")

    def test_controls(self):
        for raw in (
            {},
            {"done": True, "response": "[]"},
            {"done": True, "response": "oops"},
        ):
            self.assertEqual(school.screen(raw), [])
        with (
            patch.object(school, "request", return_value={"models": []}),
            self.assertRaises(RuntimeError),
        ):
            school.preflight()
        for i in range(120):
            self.assertEqual(school.payload("model", i)["options"]["seed"], 230000 + i)
        self.assertFalse(school.anchor("green", {"value": "red", "operation": "name"}))


if __name__ == "__main__":
    unittest.main()
