import unittest
from e42_bridge import score,decode,arithmetic


class Bridge(unittest.TestCase):
    scene=dict(objects=[dict(color="red",shape="cube"),dict(color="blue",shape="sphere")],
               relationships=dict(left=[[],[0]]))

    def test_references(self):
        def run(p):
            return score('{"p":"'+p+'"}',"program",self.scene)[0]
        self.assertEqual(run("all sphere left color"),"red")
        self.assertEqual(run("all sphere count all cube count eq not"),"no")
        self.assertEqual(run("all red all sphere union count"),"2")
        self.assertEqual(run("all cube color all sphere color eq"),"no")
        self.assertEqual(run("refuse"),"refuse")
        for p in ("all color","all green color","all count exist","all all eq","all red",
                  "all exist not not","all cube color all cube shape eq","all "*41,"import"):
            self.assertIsNone(run(p))

    def test_wire(self):
        self.assertEqual(score('{"op":"count","a":"sphere left cube","b":""}',"typed",self.scene)[0],"1")
        for v in ('{"p":"a","p":"b"}','{"p":[]}','{"p":"a","b":"c"}','null',"x"*769):
            with self.assertRaises(ValueError):
                decode(v,["p"])

    def test_exact(self):
        self.assertEqual(arithmetic("-(2+0.2)*5/2"),"-11/2")
        self.assertEqual(arithmetic("4-2-1"),"1")
        for s in ("2**5","eval(1)","2/0","2 3","1e10","9"*13,"2+"*25+"1","1.1234567"):
            with self.assertRaises(ValueError):
                arithmetic(s)
