# SPDX-License-Identifier: MPL-2.0
import unittest
from b221 import deterministic,question,parse,metrics
from b31_panels import scenes,lifetime


class Controls(unittest.TestCase):
    def test_meaning(self):
        r=dict(text="Add 3 and 4",reference="Add 4 and 3",context=None)
        self.assertEqual(deterministic(r,"arithmetic"),"same")
        self.assertEqual(deterministic(dict(r,reference="Multiply 3 by 4"),"arithmetic"),"different")
        self.assertEqual(deterministic(dict(r,reference=r["text"]),"exact"),"same")
        self.assertEqual(deterministic(dict(r,text="Do not add"),"normalized"),"unresolved")

    def test_visibility(self):
        r=dict(text="Use blue",reference="SECRET",context=None,generator="hidden",gold="hidden")
        self.assertNotIn("SECRET",str(question(r,"blind")))
        self.assertNotIn("hidden",str(question(r,"roles")))
        self.assertEqual(parse(dict(done_reason="length",response='{"label":"same"}'),"three"),"unresolved")

    def test_gate(self):
        rows=[dict(group=i,gold=g,label=l,protected=True) for i in range(100)
              for g,l in [("equivalent","same"),("meaning changed","different")]]
        self.assertTrue(metrics(rows)["gate"])
        rows[-1]["label"]="same"
        self.assertFalse(metrics(rows)["gate"])
        self.assertFalse(metrics(rows[:2])["gate"])

    def test_control(self):
        self.assertTrue(scenes(6)["A"])
        self.assertFalse(scenes(6)["B"])
        arms=lifetime("stable",10,1)["arms"]
        self.assertEqual(arms["never"]["stats"]["hits"],0)
        self.assertTrue(all(arms[k]["verified"] for k in ("fresh","never","lru")))

    def test_dense_revision_wrap(self):
        # Cross both the first invalid revision in the old schedule and its boundary.
        result = lifetime("dense", 1286, 0)
        for policy in ("fresh", "never", "lru"):
            self.assertTrue(result["arms"][policy]["verified"])
