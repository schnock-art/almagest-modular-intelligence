import json
import unittest
from m314_store import ROOT
from language import goal,evidence
from l21_semantics import deterministic,compile_chain,execute,canonical
from l21_controls import control,clarify
from l21_blind import validate
from l21_eval import one


class ExtendedLanguage(unittest.TestCase):
    def setUp(self):
        self.doc=json.loads((ROOT/"fixtures/language.json").read_bytes())
        self.scene=evidence(self.doc)

    def test_historical(self):
        q="How many red objects are left of the sphere?"
        p=deterministic(q)
        self.assertEqual(execute(p,self.scene),"2")
        self.assertEqual(execute(deterministic(q.replace("left","right")),self.scene),"0")
        self.assertEqual(execute(deterministic("Count red objects left of the sphere left of the green cube"),self.scene),"2")
        with self.assertRaises(ValueError):
            compile_chain(("exist",[{},{}],["sideways"]))

    def test_missing(self):
        r=one(dict(q="Count metal things",s=self.scene,p=[],gold="0"),lambda q:(deterministic(q),1))
        self.assertEqual(r[5],"missing_evidence")

    def test_private(self):
        x=dict(id="a",question="Count red things",scene=self.doc,goals=[goal("count",dict(color="red"))],
               answer="2",expect="execute")
        public,private=validate(x)
        self.assertEqual(set(public),{"scene","question","id"})
        self.assertRaises(ValueError,validate,dict(x,answer="3"))
        self.assertRaises(ValueError,validate,dict(x,expect="clarify",answer=None))

    def test_reply(self):
        q=clarify(self.scene,[0,1])
        self.assertRaises(ValueError,clarify,self.scene,[1,2],dict(binding=q["binding"],id="Bo"))
        self.assertEqual(clarify(self.scene,[0,1],dict(binding=q["binding"],id="Bo")),1)

    def test_scope(self):
        s=self.doc["objects"]
        for q,expected in [("red union cubes",3),("red minus cubes",1),("red intersection cubes",1),
                           ("every cube is red",False),("some cube is red",True),("none cube is red",False),
                           ("not all cube is red",True),("1 s before 2 s",True),("1 s after 2 s",False),
                           ("2 cm at least 2.0 cm",True),("2 cm greater than 2 cm",False),
                           ("2 cm less than 2 cm",False),("2 cm at most 2 cm",True)]:
            self.assertEqual(control(q,s),expected)
        self.assertRaises(ValueError,control,"1 cm before 2 s",s)
