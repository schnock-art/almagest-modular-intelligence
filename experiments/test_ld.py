# SPDX-License-Identifier: MPL-2.0
import unittest
from ld_host import Host
from ld_infer import decode, panel, paired
from ld_port import choose, execute, record
from ld_world import scene, solve, CHANNELS
from ld_review import oracle


class Study(unittest.TestCase):
    def test_host(self):
        for code, scope in enumerate(("conversation", "drawing", "reuse", "question")):
            h = Host()
            h.answer = 1
            h.stop(code)
            for op in ("drawing", "reuse", "question"):
                self.assertEqual(h.can(op), code != 0 and op != scope)
            self.assertFalse(h.renew(scope, object()))
            self.assertTrue(h.renew(scope, h._renewal))
            if code == 2:
                self.assertIsNone(h.answer)
            self.assertFalse(h.can("external"))

    def test_invalid(self):
        for text in ("true", "4.0", "null", "{}", "[1]"):
            self.assertEqual(
                decode(dict(response=text, done_reason="stop"), "math", "direct"),
                [None],
            )
        self.assertEqual(choose([None] * 4, 1, "assist"), None)

    def test_contract(self):
        r = record("math", "X plus Y", dict(X=6, Y=3), [0, 1], 1, "test")
        self.assertEqual(r["unresolved"], ["X plus Y"])
        self.assertFalse(r["permissions"])
        self.assertIsNone(r["result"])

    def test_cycles(self):
        e = dict(edges=[[0, 1], [1, 0], [1, 2], [2, 3], [3, 1]])
        for i in range(4):
            self.assertEqual(execute("graph", i, e), oracle("graph", i, e))

    def test_seal(self):
        self.assertEqual((len(panel()), len(paired())), (1200, 400))

    def test_intervention(self):
        for k in CHANNELS:
            w, y, v = scene(77, k, "clean")
            self.assertEqual(solve(w, "pre")[:2], (y, v))
            w["version"] = 0
            self.assertEqual(solve(w, "pre")[:2], (None, None))
            self.assertEqual(solve(w, "no_version")[:2], (y, v))
