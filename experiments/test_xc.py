# SPDX-License-Identifier: MPL-2.0
import unittest
from dataclasses import replace
from xc_choice import select, PROVIDERS
from xc_world import worlds, twins
from xc_evidence import D, assess
from xc_witness import recover
from xc_trial import commission, run
from sk_port import factory, Host, local, offer, binding
from xc_gallery import story


class Consolidation(unittest.TestCase):
    def test_question(self):
        _, t, ordinary, w = next(x for x in worlds(11000) if x[0] == "hidden")
        available = [i for i in D if i != t]
        base = assess(t, ordinary, w.__getitem__, "ordinary", available)
        self.assertNotEqual(base["answer"], w[t])
        other = assess(t, ordinary, w.__getitem__, "adequacy", available)
        self.assertIsNone(other["answer"])
        self.assertNotIn(t, dict(other["events"]))
        self.assertFalse(other["detected"])
        for histogram in ([1] * 8, [0] * 8, [1] * 7, [True] * 8):
            result = recover(
                t,
                ordinary,
                available,
                w.__getitem__,
                lambda: 7,
                lambda: histogram,
                "full",
                1,
            )
            self.assertIsNone(result[0])

    def test_twins(self):
        pairs = [p for p in twins(11003) if p[1] == "sealed"]
        self.assertEqual(sum((p[3] or 0) == p[2] for p in pairs), len(pairs) // 2)

    def test_contract(self):
        menu = {
            k: dict(available=False, price=1, estimate=0.5, support=1, history=0.5)
            for k in PROVIDERS
        }
        self.assertIsNone(select(menu, 1, "integrated"))
        menu["school"]["available"] = True
        self.assertIsNone(select(menu, 0, "cheap"))
        self.assertEqual(select(menu, 1, "cheap"), "school")

    def test_grants(self):
        c = commission(11001, 0)
        p = offer(c.lesson[1])
        w = factory("Linden", 7)
        h = Host()
        self.assertTrue(local(w, h, p, c.checks))
        self.assertIsNone(w.use(h, 0))
        h.grant(w.name, "answer", binding(p), 2)
        self.assertIsNotNone(w.use(h, 0))
        h.revoke(w.name, "answer", binding(p))
        self.assertIsNone(w.use(h, 0))
        snapshot = w.snapshot()
        w.rollback()
        w.restore(snapshot)
        self.assertIsNone(w.use(h, 0))
        for field in (dict(final=False), dict(allowed=False), dict(destination="away")):
            self.assertIsNone(
                run(replace(c, view=replace(c.view, **field)), "local")[1]
            )

    def test_gallery(self):
        info, blobs = story()
        self.assertEqual(len(blobs), 6)
        self.assertNotEqual(info["target"], info["retained"][info["target"]])
