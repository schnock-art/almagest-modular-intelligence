"""Grounding guards on supplied synthetic evidence only."""
import sys
from pathlib import Path
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"))
from l3_ground import parse,decide,detect,context,needs
from l3_data import draw


class Grounding(unittest.TestCase):
    def test_stale_and_unknown(self):
        g=parse("Check the joint conditions")
        c=dict(revision=1,age_ms=0,frame="image",complete=True,conflict=False)
        tokens=[dict(text=t,confidence=90) for t in ("A 20.0 C","B 30.0 C")]
        def status(ctx,rows=tokens):
            return decide(g,dict(ctx=ctx,tokens=rows),ctx)["status"]
        self.assertEqual(status(c),"unknown")
        for patch in (dict(complete=False),dict(frame="local"),dict(age_ms=1001),dict(conflict=True)):
            self.assertEqual(status(dict(c,**patch)),"refused")
        for rows in [tokens[:1],tokens*2,[tokens[0],dict(tokens[1],confidence=49)],
                     [tokens[0],dict(tokens[1],text="B 31.0 V")]]:
            self.assertEqual(status(c,rows),"refused")
        self.assertEqual(needs(parse("Read instrument A")),["A"])

    def test_bindings(self):
        objects=[dict(x=x,y=80,color=c,shape=s) for x,c,s in
                 [(100,"red","cube"),(220,"blue","sphere"),(340,"red","cube"),(480,"green","sphere")]]
        rgb=draw(objects)
        ctx=context(rgb)
        ev=dict(ctx=ctx,objects=detect(rgb))
        g=parse("How many red objects are left of the sphere?")
        self.assertEqual(decide(g,ev,ctx)["status"],"clarify")
        self.assertEqual(decide(g,ev,dict(ctx,revision=2))["status"],"refused")
        self.assertRaises(ValueError,detect,rgb[:,100:])
        self.assertRaises(ValueError,parse,"How many red objects are left of the sphere in world coordinates?")
