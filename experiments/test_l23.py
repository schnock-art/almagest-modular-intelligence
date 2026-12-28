import unittest
from l22_graph import run,plan,signature
from l22_parse import translate
from l3_interaction import request,reply,example


class Graph(unittest.TestCase):
    def setUp(self):
        self.s=example()
        self.s.update(frame="observer")

    def answer(self,q):
        return run(translate(q)[0],self.s)

    def test_branches(self):
        self.assertEqual(self.answer("Are there more cubes than spheres?"),"yes")
        self.assertEqual(self.answer("Are there fewer cubes than spheres?"),"no")
        self.assertEqual(self.answer("Are there the same number of cubes and spheres?"),"no")
        self.assertEqual(self.answer("Count red things except cubes"),"0")
        self.assertEqual(self.answer("Count objects that are either red or blue"),"6")
        self.assertEqual(self.answer("Every cube is red"),"yes")
        self.assertEqual(self.answer("Not every cube is red"),"no")
        self.assertEqual(self.answer("Some sphere is red"),"no")
        self.assertEqual(self.answer("None of the spheres are red"),"yes")
        self.assertRaises(ValueError,self.answer,"What color is the sphere?")

    def test_edges(self):
        self.assertRaises(ValueError,plan,[("count",[0],[])])
        p=translate("Are there more cubes than spheres?")[0]
        self.assertLess(len(plan(p)["nodes"]),len(p))
        self.assertRaises(ValueError,plan,p,"integer")
        self.s["objects"]=[]
        self.assertEqual(self.answer("Every sphere is red"),"yes")
        self.assertEqual(self.answer("Count cubes"),"0")
        self.s["complete"]=False
        self.assertRaises(ValueError,self.answer,"Count cubes")

    def test_context(self):
        self.assertRaises(ValueError,self.answer,"Count metal objects")
        self.s["frame"]="world"
        self.assertRaises(ValueError,self.answer,"Count objects")

    def test_scope(self):
        for axis in ["image","local"]:
            c=request(self.s,axis,"count")
            self.assertEqual(set(c["values"].values()),{2})
            self.assertTrue(c["unresolved"])
        self.assertEqual(request(self.s,"image","list")["status"],"agreement")
        for goal in ("ids","list","target"):
            state=request(self.s,"local",goal)
            self.assertEqual(state["status"],"clarify")
            valid=dict(binding=state["binding"],id="R")
            self.assertRaises(ValueError,reply,self.s,"local",state,dict(valid,id="both"))
            self.assertRaises(ValueError,reply,dict(self.s,revision=2),"local",state,valid)
            self.assertEqual(reply(self.s,"local",state,valid)["effects"],[])
