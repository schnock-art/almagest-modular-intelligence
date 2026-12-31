# SPDX-License-Identifier: MPL-2.0
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sqlite3

from b22_review import controls, prompt, clears
from b22_analysis import estimate
from b3_exam import scene_rows, report
from b3_compare import compare


class Examination(unittest.TestCase):
    def test_blind(self):
        row = next(controls())
        first = prompt(row, "blind")
        changed = dict(row, reference="SECRET", generator="SECRET", state="SECRET")
        self.assertEqual(first, prompt(changed, "blind"))
        self.assertNotIn(row["text"], str(prompt(changed, "reconstructed", ["readback"])))
        self.assertNotIn("SECRET", str(first))

    def test_gate(self):
        self.assertFalse(clears([]))
        rows = []
        for group in range(100):
            for label in ("equivalent", "meaning changed"):
                rows.append(dict(source=dict(gold=label, group=group, protected=True),
                                 verdicts=dict(direct=label, reconstructed=label)))
        self.assertTrue(clears(rows))
        rows[-1]["verdicts"]["direct"] = "equivalent"
        self.assertFalse(clears(rows))

    def test_absence(self):
        self.assertIsNone(estimate([])["rate"])
        self.assertIsNone(estimate([(1,1),(1,0)])["interval"])

    def test_routes(self):
        rows = scene_rows(5,5523)
        self.assertTrue(rows["A"]["ok"])
        self.assertFalse(rows["B"]["committed"])
        self.assertTrue(scene_rows(1,5523)["B"]["ok"])

    def test_membership(self):
        with TemporaryDirectory() as d:
            paths = [Path(d)/k for k in ("old","new")]
            for n, folder in enumerate(paths):
                folder.mkdir()
                with sqlite3.connect(folder/"cases.sqlite3") as db:
                    db.executescript("create table identity(config text);create table cases(id integer primary key,body text);")
                    config=dict(profile="Smoke",snapshot=folder.name,seed=1,panel=1,evaluator="test")
                    db.execute("insert into identity values(?)",(json.dumps(config),))
                    for i in range(1,3+2*n,2):
                        db.execute("insert into cases values(?,?)",(i,json.dumps(scene_rows(i,1))))
                    self.assertIsNone(report(db, folder, config)["forecasts"]["F06"])
                db.close()
            result=compare(*paths)
            self.assertEqual(result["candidate_only"],2)
            self.assertEqual(result["paired"]["spatial/A"]["gained"],0)

