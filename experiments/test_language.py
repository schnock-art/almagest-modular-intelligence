import json
import unittest
from language import ask,evidence,goal,solve,parse
from l_data import scan
from m314_store import ROOT


class Language(unittest.TestCase):
    def setUp(self):
        self.doc=json.loads((ROOT/"fixtures/language.json").read_bytes())

    def test_direction(self):
        for r,y in [("left","2"),("right","0")]:
            self.assertEqual(ask(f"How many red objects are {r} of the sphere?",self.doc)["answer"],y)
        self.assertEqual(ask("Are there no red objects right of the ball?",self.doc)["answer"],"yes")

    def test_uncertainty(self):
        x=ask("Count red objects left of the cube",self.doc)
        self.assertFalse(x["agreement"])
        self.assertIsNone(x["answer"])
        self.assertTrue(ask("Count purple objects left of the cube",self.doc)["agreement"])
        for q in ["Count shiny objects","Count red green blocks","Count things left of the yellow sphere","Count objects left of it","Count","delete"]:
            self.assertEqual(ask(q,self.doc)["status"],"refused")

    def test_integrity(self):
        s=evidence(self.doc)
        g=goal("count",{})
        self.assertRaises(ValueError,solve,g,s,{})
        g["result"]="truth"
        self.assertRaises(ValueError,solve,g,s)
        self.doc["frame"]="other"
        self.assertRaises(ValueError,evidence,self.doc)
        self.assertEqual(ask("Convert 1.2 m to cm")["answer"],"120")
        self.assertEqual(ask("Convert 1 m to s")["reason"],"dimension")

    def test_scan(self):
        self.assertEqual(scan("walk after jump twice"),["I_JUMP","I_JUMP","I_WALK"])

    def test_wire(self):
        from l_interface import respond,strict
        self.assertRaises(ValueError,strict,'{"op":"count","op":"exist"}')
        self.assertRaises(ValueError,respond,"Are there all red objects?",self.doc,"execute")
        self.assertRaises(ValueError,respond,"Count red objects",self.doc,"validate")
        g=parse("Count red things")
        self.assertEqual(respond(json.dumps(g),self.doc,"validate")["status"],"valid")
        self.assertNotIn("answer",respond("Convert 1 m to cm",None,"interpret")["goal"])

    def test_graph(self):
        from l_graph import graph
        s=evidence(self.doc)
        p=[("scene",[],[]),("count",[0],[])]
        self.assertEqual(graph(p,s,"integer"),"4")
        for bad in [p+[("unique",[1],[])],p+[("exist",[2],[])],p+[("shell",[1],[])]]:
            self.assertRaises(ValueError,graph,bad,s,"integer")
        self.assertRaises(ValueError,graph,p,s,"truth")
