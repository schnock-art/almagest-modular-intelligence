# SPDX-License-Identifier: MPL-2.0
import unittest
from dataclasses import replace
from x_trial import block, run, channel
from x_plan import paths, solve, project
from sk_port import Host, factory, offer, local


class Integration(unittest.TestCase):
    def setUp(self):
        self.a, self.d, self.l = block(1, "smoke")

    def test_search(self):
        v = self.a.view
        self.assertEqual(list(paths(v.goal, "samples", v.ports)), [self.a.route])
        self.assertEqual(
            solve(v, channel(self.a, "typed"), ("report",))[1]["status"], "composition"
        )
        self.assertEqual(project([19, 20, 21, 22], 1, 20), (0, -1, -1, 1))

    def test_residual(self):
        v = replace(self.a.view, goal="", words="make a report and publish")
        self.assertEqual(solve(v, channel(self.a, "typed"))[1]["status"], "concept")

    def test_effect(self):
        for kw in (dict(destination="public"), dict(final=False), dict(budget=1)):
            self.assertIsNone(run(replace(self.a, view=replace(self.a.view, **kw)))[1])

    def test_restoration(self):
        p = offer(self.l.lesson[1])
        w, h = factory("Linden", 7), Host()
        self.assertTrue(local(w, h, p, self.l.checks))
        w.restore(w.snapshot())
        self.assertIsNone(w.use(h, 0))
        self.assertIsNone(run(self.l, "withdraw")[1])

    def test_no_teacher(self):
        mem = {}
        self.assertEqual(run(self.l, "none")[0]["status"], "procedure")
        self.assertTrue(run(self.l, "local", mem)[0]["success"])
        self.assertTrue(run(self.l, "none", mem)[0]["success"])
