# SPDX-License-Identifier: MPL-2.0
import unittest
from graphlib import CycleError
from lb_cache import check_adapter, stream, service
from lb_conserve import canonical, trial
from lb_demo import Local, context, binding, affected, restore, revise
from lb_identity import trials, track, readings, gardens
from lb_follow import verify_members, correspondence
from lb_gallery import gallery
from lb_transfer import intention
from lb_dialogue import apply
from ling_bind import guarded


class Conservation(unittest.TestCase):
    def test_bounds(self):
        self.assertEqual(canonical("limit", (1, "m")), canonical("limit", (100, "cm")))
        self.assertNotEqual(canonical("limit", (1, "m")), canonical("limit", (1, "s")))
        for row in trial(580000):
            self.assertEqual(row["valid"], row["scores"]["ledger"][0])
            self.assertEqual(not row["valid"], row["scores"]["ledger"][1])

    def test_projection(self):
        check_adapter()
        early, late = binding()
        self.assertEqual(early["correct"], early["all_red"])
        self.assertNotEqual(late["correct"], late["all_red"])
        self.assertFalse(early["mixed_allowed"])
        s = dict(
            kinds=["valves"], objects=[("red", 1, 0)], complete=False, source="test"
        )
        self.assertFalse(verify_members(s, [0]))
        self.assertIsNone(guarded("count red valves", s).get("value"))
        s["complete"] = True
        self.assertFalse(verify_members(s, [0, 0]))

    def test_tracking(self):
        cases = trials(580000)
        self.assertEqual(correspondence(cases)["description_correct"], 1)
        for c in cases[-3:]:
            self.assertFalse(c["choices"]["continuity"])
        p = cases[0]["before"]
        self.assertEqual(track(p, [p, p], "continuity"), [0, 1])

    def test_authority(self):
        h = Local()
        self.assertTrue(h.permits(h.token, "preview", 1, True))
        for args in [
            (Local().token, "preview", 1, True),
            (h.token, "preview", 2, True),
            (h.token, "remote", 1, True),
            (h.token, "preview", 1, False),
        ]:
            self.assertFalse(h.permits(*args))
        h.revoked = True
        self.assertFalse(h.permits(h.token, "preview", 0, True))
        self.assertFalse(revise()["revisions"][-1]["preview"])

    def test_dependencies(self):
        with self.assertRaises(CycleError):
            affected({"a": ["a"]}, ["a"])
        with self.assertRaises(ValueError):
            affected({"a": ["b"]}, ["a"])
        self.assertEqual(affected(revise()["graph"], ["legend"]), ["caption", "legend"])
        self.assertIsNone(revise()["revisions"][2]["caption"])

    def test_updates(self):
        for dense in (True, False):
            data = stream(580000, 16, 16, dense)
            for mode in ("current", "prefix", "dependencies", "selective"):
                r = service(*data, mode)
                self.assertEqual((r["correct"], r["denied"]), (16, 1))

    def test_undo(self):
        self.assertEqual(restore(20)["status"], "clarify")
        self.assertNotEqual(restore(20, "absolute"), restore(20, "relative"))
        self.assertEqual(restore(None)["status"], "missing history")
        h = context()["history"]
        self.assertEqual(h[-1]["state"], h[0]["state"])
        self.assertFalse(any(x["permissions"] for x in h))
        with self.assertRaises(ValueError):
            apply(h[0]["state"], "left", [])

    def test_garden(self):
        r = readings(gardens(580000))
        self.assertEqual(r["conventions"]["material"], [6])
        self.assertEqual(r["questions"][1]["alternatives"], [5, 6, 7])
        self.assertEqual(gallery()["original_marks"][:6], [5, 4, 3, 2, 1, 0])

    def test_projections(self):
        import json
        from m314_store import ROOT
        from lb_removal import study

        self.assertEqual(
            study(), json.loads((ROOT / "docs/l4b-plans.json").read_text())
        )

    def test_goal(self):
        with self.assertRaises(ValueError):
            intention("count direct roads upstream")
