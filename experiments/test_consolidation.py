"""Regression guards for synthetic consolidation analysis."""
import unittest

import consolidation
import repair


class GateTests(unittest.TestCase):
    def test_rejection_takes_precedence(self):
        rows = [dict(costs=dict(complete=80, manual=100, compiler=95, flat=200),
                     extra=1, regret=-15)]*5
        self.assertTrue(consolidation.lifetime_gate(rows)[1])
        self.assertIn("m3.5", repair.CONSOLIDATION)

    def test_noise_alone_is_inconclusive(self):
        rows = [dict(gain=0, churn=1, unsafe=False)]*5
        ok, bad, _ = consolidation.recursive_gate("m3.5.7", rows)
        self.assertFalse(ok or bad)

    def test_discovery_control(self):
        row = {"cells": {name: {m: {"hit": n} for m, n in
                [("frequency", 7), ("cost", 8)]} for name in ("shift", "stable")}}
        report = consolidation.summarize(("m3.5.1", row))
        self.assertEqual(report["stable"], 1)
        self.assertEqual(report["frequency"], [.875, .875])
