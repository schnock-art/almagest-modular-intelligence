"""Local mocks and bounded release regression."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import m6
from m6_check import check, graph
from m6_report import summarize


class Controls(unittest.TestCase):
    def test_population(self):
        seen = set()
        for profile, size in m6.BLOCKS.items():
            plans = list(m6.cells(profile))
            seeds = {p[0]["seed"] % 180 for p in plans}
            self.assertEqual(len(seeds), size)
            self.assertFalse(seeds & seen)
            seen |= seeds

    def test_individual(self):
        q = dict(kind="revision", arm="repair", seed=181, n=1, cap=4)
        old, _ = graph(181, 0)
        records = []
        for event in range(1, 10):
            result, affected = graph(181, event)
            records.append(dict(after=result, rollback=old, repair=1,
                                dirty=[i in affected for i in range(24)]))
        row = dict(initial=old, records=records, wall=10, rpc=11)
        self.assertEqual(check(q, row)["preserved"], 162)
        records[7]["dirty"][181 % 8] = False
        with self.assertRaises(ValueError):
            check(q, row)

    def test_checkpoint(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"pair"
            with patch("m314_store.os.fsync", side_effect=OSError):
                with self.assertRaises(OSError):
                    m6.save(p, "1", [1])
            self.assertFalse(p.exists())
            m6.save(p, "1", [1])
            with self.assertRaises(ValueError):
                m6.read(p, "2")
            p.write_bytes(p.read_bytes()[:-1])
            with self.assertRaises(ValueError):
                m6.read(p, "1")

    def test_forecast(self):
        rows = [dict(kind="mixed", n=1000, seed=i, cap=4, arm=a, bytes=600,
                     wall=10 if a=="cost" else 15, errors=0)
                for i in range(32) for a in ("selective", "cost")]
        def forecast():
            return summarize(rows, "Comprehensive")["forecast"]
        self.assertEqual(forecast()["F08"], -50)
        self.assertIsNone(forecast()["F07"])
        rows[1]["errors"] = 1
        self.assertIsNone(forecast()["F08"])
        rows.pop()
        self.assertIsNone(forecast()["F08"])

    @unittest.skipUnless(m6.BIN.exists(), "build release m6 first")
    def test_worker(self):
        with m6.launch() as proc:
            for plan in m6.cells("Smoke"):
                data = [m6.rpc(proc, q) for q in plan]
                for row in m6.reduce_cell(plan, data):
                    if row["arm"] != "aggressive":
                        self.assertEqual(row["errors"], 0, row)
                if plan[0]["kind"]=="school":
                    states = {q["arm"]:r for q,r in zip(plan,data)}
                    self.assertEqual(states["repeated"]["before"],states["transplant"]["before"])
                    for name in ("remove", "equalize"):
                        self.assertEqual(states[name]["routes"][-100:],states["none"]["routes"])
            proc.stdin.close()
