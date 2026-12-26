import unittest
from e4_blind import diagnose


class Blind(unittest.TestCase):
    def score(self,values,keys=("r","s")):
        rows=[(100,dict(zip(keys,(x,100-x)))) for x in values]
        trials={"cheap":[(100,50,True)]*3,"bad":[(100,1,False)]*3,
                "null":[(100,100,True)]*3}
        return diagnose(rows,dict.fromkeys(reversed(keys),4),trials,keys,2000)

    def test_hidden(self):
        for keys in [("a","z"),("z","a")]:
            d=self.score([80,75,85],keys)
            self.assertEqual(d["call"],keys[0])
            self.assertEqual(d["invest"],"cheap")
            self.assertNotIn("bad",d["forecasts"])
            self.assertEqual(d["half_gain"],.4)

    def test_noise(self):
        for xs in ([90],[90,10,90],[51,49,50],[55,55,55]):
            self.assertTrue(self.score(xs)["measure_more"])

    def test_overlap(self):
        with self.assertRaises(ValueError):
            diagnose([(5,{"a":4,"b":3})],{"a":1,"b":1},{},["a","b"],5)

    def test_cost(self):
        d=diagnose([(5,{"a":5})]*3,{"a":1},{"x":[(5,4,True)]*3},["a"],120)
        self.assertIsNone(d["invest"])
        self.assertEqual(d["trial"],"x")
