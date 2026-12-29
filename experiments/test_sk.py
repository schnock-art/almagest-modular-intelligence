import unittest
from dataclasses import replace
from sk_port import Host, factory, offer, local, binding, inspect, ORDER, typed


class PassportTest(unittest.TestCase):
    def setUp(self):
        self.p = offer(("literal", ((0, False),)))
        self.v = tuple((x, x % 2) for x in range(16))
        self.h = Host()
        self.w = factory("student", 8)

    def test_inspect(self):
        for v in [
            None,
            (),
            ("if", ()),
            ("other", ((0, False),)),
            ("literal", ((True, True),)),
            ("or", ((1, False), (1, True))),
        ]:
            self.assertFalse(typed(v))
        for change in [
            dict(content="changed"),
            dict(order=(0,) * 7),
            dict(unit="mm"),
            dict(effect="publish"),
            dict(estimate=0),
            dict(unresolved=("cold",)),
            dict(disclosure="unknown"),
        ]:
            self.assertNotEqual(
                inspect(replace(self.p, **change), "a43.v1", ORDER), "ok"
            )

    def test_privilege(self):
        w, h, p = self.w, self.h, self.p
        self.assertFalse(w.admit(p, h, self.v))
        self.assertFalse(local(w, h, p, ((1, 1),) * 16))
        self.assertTrue(local(w, h, p, self.v))
        self.assertIsNone(w.use(h, 0))
        h.grant(w.name, "teach", binding(p), 1)
        self.assertIsNone(w.use(h, op="teach"))
        h.grant(w.name, "answer", binding(p), 2)
        self.assertIsNone(w.use(h, 128))
        self.assertEqual(w.use(h, 1), 1)
        h.epoch += 1
        self.assertIsNone(w.use(h, 1))

    def test_quarantine(self):
        w, h, p = self.w, self.h, self.p
        self.assertTrue(local(w, h, p, self.v))
        h.grant(w.name, "answer", binding(p), 2)
        before = w.snapshot()
        self.assertFalse(local(w, h, offer(("literal", ((0, True),))), self.v))
        self.assertEqual(before, w.snapshot())
        self.assertEqual(w.use(h, 3), 1)
        self.assertIsNone(factory("fork", 8).use(h, 3))
        with self.assertRaises(ValueError):
            factory("fork", 8).restore(before)
        h.revoke(w.name, "answer", binding(p))
        w.restore(before)
        self.assertIsNone(w.use(h, 3))
        self.assertTrue(local(w, h, p, self.v))
        self.assertIsNone(w.use(h, 3))

    def test_rebinding(self):
        h, w, p = self.h, self.w, self.p
        self.assertTrue(local(w, h, p, self.v))
        h.grant(w.name, "answer", binding(p), 1)
        w.dep = "retired"
        self.assertIsNone(w.use(h, 1))
