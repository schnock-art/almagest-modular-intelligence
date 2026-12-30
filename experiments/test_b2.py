# SPDX-License-Identifier: MPL-2.0
"""Synthetic-only durability, admission, dependency and access checks."""

import unittest, tempfile
from unittest.mock import patch
from b2_store import Store, Miss, Damage, POLICY
from b2_model import spec, ROOT, library
from b2_generate import Queue, parse
from b2_score import solve
from b2_cli import panel
from b2_tasks import checked
from b2_quality import accept, normal
from b2_words import literal


def negatives(s):
    req = spec("small", "exact", {"type": "string"}, 19, 0)
    req.update(context="one", evidence=[1])
    i, _ = s.get("raw", req, lambda: "cached")
    cases = []
    for k in req:
        changed = {**req, k: [req[k], "other"]}
        try:
            s.get("raw", changed)
        except Miss:
            cases.append(k)
        else:
            raise AssertionError(k)
    assert s.get("raw", dict(reversed(list(req.items()))))[0] == i
    for k in (
        "reference",
        "evaluator",
        "evidence",
        "metric",
        "rubric",
        "threshold",
        "equivalence",
    ):
        s.get("evaluation", {k: 1}, lambda: True, [i])
        try:
            s.get("evaluation", {k: 2}, parents=[i])
        except Miss:
            cases.append("score_" + k)
        else:
            raise AssertionError(k)
    return cases


class Cache(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.s = self.open()

    def open(self, scope="development", policy=None):
        s = Store(self.tmp.name, scope, policy)
        self.addCleanup(s.close)
        return s

    def test_keys(self):
        self.assertGreaterEqual(len(negatives(self.s)), 20)

    def test_roles(self):
        self.s.group("scene")
        a = self.open("regression")
        self.assertRaises(PermissionError, a.group, "scene")
        i, _ = self.s.get("raw", {}, lambda: "one")
        self.assertRaises(Miss, a.read, i)
        for k in ("retention", "evaluation", "storage", "expiry", "terms", "training"):
            b = self.open(policy={**POLICY, k: "changed"})
            self.assertRaises(PermissionError, b.read, i)
        self.assertRaises(PermissionError, Store, self.tmp.name, "training")
        self.assertRaises(ValueError, library, ROOT / "target")

    def test_integrity(self):
        a, _ = self.s.get("raw", 1, lambda: 2)
        b, _ = self.s.get("parsed", 2, lambda: 3, [a])
        self.s.db.execute("update nodes set body=? where id=?", (b"bad", a))
        self.assertRaises(Damage, self.s.read, b)
        self.assertEqual(self.s.verify(), 2)
        self.assertRaises(Damage, self.s.get, "raw", 1, lambda: 4)

    def test_withdraw(self):
        other = self.open()
        a, _ = self.s.get("raw", 1, lambda: 2)
        self.assertRaises(PermissionError, self.s.purge, True)
        self.s.withdraw()
        self.assertRaises(PermissionError, other.read, a)
        self.assertRaises(PermissionError, other.get, "raw", 1, lambda: 2)
        self.assertEqual(self.s.purge(), 1)
        self.assertEqual(self.s.purge(True), 1)
        self.assertEqual(self.s.purge(), 0)

    def test_interruption(self):
        self.s.get("raw", 1, lambda: 5)

        def fail():
            raise InterruptedError

        self.assertRaises(InterruptedError, self.s.get, "raw", 2, fail)
        s = self.open()
        self.assertEqual(s.get("raw", 1, fail)[1], 5)
        self.assertRaises(Miss, s.get, "raw", 2)
        self.assertEqual(s.get("raw", 2, lambda: 6)[1], 6)

    def test_solver(self):
        public = {"text": "add"}
        with Queue(self.s, "small") as q:

            def call(req):
                self.assertNotIn("reference", req["prompt"])
                return dict(response='"A"', done_reason="stop")

            q.call = call
            i, _ = solve(q, public, "A")
            self.assertEqual(solve(q, public, "A")[0], i)
            self.assertFalse(solve(q, public, "B")[1]["ok"])
            self.assertNotEqual(solve(q, public, "A", parser=2)[0], i)
            self.assertNotEqual(solve(q, public, "A", evaluator=2)[0], i)
            self.assertEqual(self.s.stats["calls"], 1)
            solve(q, public, "A", draw=2)
            solve(q, {**public, "evidence": 1}, "A")
            self.assertEqual(self.s.stats["calls"], 3)
        with (
            patch("b2_generate.worker", side_effect=AssertionError),
            Queue(self.s, "large", offline=True) as q,
        ):
            self.assertRaises(Miss, solve, q, public, "A")

    def test_protected(self):
        a = self.open("protected")
        i = panel(a, 100000, 2)
        self.assertEqual(len(a.read(i)["parents"]), 4)
        self.assertRaises(PermissionError, panel, a, 100000, 1)

    def test_words(self):
        self.assertNotEqual(normal("select red"), normal("select except red"))
        self.assertFalse(accept(0, "Do not add 11 and 101"))
        self.assertFalse(accept(0, "Add 11 and 101 = 112"))
        self.assertTrue(accept(0, literal(0, "Add eleven and one hundred one")))
        self.assertEqual(
            parse(dict(done_reason="length", response='["a"]'), 1, "typed"), [None]
        )

    def test_tasks(self):
        for j in range(170):
            for v in (0, 1):
                self.assertFalse(checked(j, v)["permissions"])

    def test_registry(self):
        from b2_cli import reserve
        from b2_generate import author

        s = self.open("protected")
        reserve(s, 300000, 2, self.tmp.name)
        with tempfile.TemporaryDirectory() as root:
            t = Store(root, "protected")
            try:
                self.assertRaises(PermissionError, reserve, t, 300001, 1, self.tmp.name)
            finally:
                t.close()
        self.assertNotEqual(
            author("small", 7, 1, "typed", 0)["seed"],
            author("small", 7, 1, "typed", 1)["seed"],
        )
