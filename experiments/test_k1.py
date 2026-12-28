import unittest, importlib.util


@unittest.skipUnless(importlib.util.find_spec("numpy"), "NumPy")
class Connections(unittest.TestCase):
    def test_invariance(self):
        from k1_core import np, relative

        z = np.array([[1.0, 2.0], [-1.0, 2.0]])
        np.testing.assert_allclose(
            relative(z, z), relative(z[:, ::-1] * 3, z[:, ::-1] * 3)
        )
        with self.assertRaises(ValueError):
            relative(z, z[:0])
        with self.assertRaises(ValueError):
            relative(z, np.zeros((2, 2)))
        with self.assertRaises(ValueError):
            relative(z, z, "confidence")

    def test_scope_and_rollback(self):
        from k1_core import setup, fit, rng, sample, np
        from k1_port import Slot, offer, relative_head

        a, b, x, y, u, v, p = setup("layout", 1100001)
        val, lab = sample("layout", rng(1100001, "validation"), 128)
        obs = p[:64]
        codes = b(obs)
        model = relative_head(a(x), y, a(obs))
        s = Slot("layout", b, fit(b(u), v))
        record = offer("layout", a, b, obs, model, codes, "training")

        def guard(view=obs, truth=lab[:, 0], origin="check"):
            return s.certify(record, view, model, codes, val, truth, origin)

        baseline = s.predict(p)
        self.assertEqual(guard(obs[::-1]), "order")
        self.assertEqual(guard(origin="training"), "provenance")
        self.assertEqual(guard(truth=~lab[:, 0]), "validation")
        self.assertIsNone(s.installed)
        self.assertEqual(guard(), "accepted")
        np.testing.assert_array_equal(baseline[:, 1], s.predict(p)[:, 1])
        s.installed[2][0, 0] += 1
        with self.assertRaises(ValueError):
            s.predict(p)
        s.rollback()
        np.testing.assert_array_equal(baseline, s.predict(p))

    def test_active_information(self):
        from k1_core import setup, fit, rng, sample
        from k1_port import active

        a, b, x, y, u, v, p = setup("meter", 1100002)
        calls = []

        def observe(q):
            calls.append(len(q))
            return a(q)

        z = a(x)
        diag = {k: sample("meter", rng(1100002, str(k)), 32) for k in (8, 12, 16)}
        logs = active(observe, b, p, z, y, fit(z, y), diag)
        self.assertEqual(calls, ([8] + [1] * 8) * 4)
        for log in logs.values():
            self.assertEqual(len(set(log["records"][-1]["indices"])), 16)
