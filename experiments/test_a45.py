import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import a45
from a45_tasks import audit_path,request,audit_probes
from a45_probes import histories,retain,answer,view,probes
from a45_report import summarize


class Controls(unittest.TestCase):
    def test_equivalent_histories(self):
        x,y=histories(21)
        self.assertNotEqual(x,y)
        self.assertEqual(retain(x,"structured",10,21),retain(y,"structured",10,21))
        self.assertNotEqual(answer(x,"full","discarded",249),answer(y,"full","discarded",249))
        self.assertIsNone(answer(retain(x,"structured",10,21),"structured","discarded",249))

    def test_scope(self):
        self.assertEqual(view((47,60,True,True),"eligible","purpose"),0)
        self.assertIsNone(view((47,None,True,False),"balance","purpose"))
        self.assertEqual(view((47,None,True,False),"size","purpose"),47)
        self.assertIsNone(view((47,60,False,False),"size","purpose"))

    def test_expansion(self):
        q=(21,"braid",16,4)
        data=a45.measure((q,["hierarchy","compiled"]),None)
        self.assertEqual(data["hierarchy"]["answers"],data["compiled"]["answers"])
        self.assertEqual(audit_path(q,"hierarchy",data["hierarchy"])["nested"],1)
        data["hierarchy"]["rules"][0]=[4,4]
        with self.assertRaises(ValueError):
            audit_path(q,"hierarchy",data["hierarchy"])

    def test_reduction_mock(self):
        # Synthetic timing and mock labels only. Never generate held-out trees.
        rows=[]
        for s in range(32):
            for a in ("supplied","compiled","hierarchy"):
                for k in ("mirror","fork","repeat","braid"):
                    for d in (2,4,6):
                        rows.append(((s,k,16,d),a,dict(service=int(a!="compiled"),nested=1,wall=10)))
                for n in (1,10,100,1000,10000):
                    rows.append(((s,"expensive",n,5),a,dict(wall=15 if a=="hierarchy" else 10)))
            for a in ("bridge/inferred","context/size","context/purpose","memory/random/10",
                      "memory/structured/10","memory/procedure/100","collision/0","collision/1"):
                rows.append(((s,"probes",1,0),a,dict(valid=1,total=2,accepted=1,false=0,
                    decisions=2 if a.endswith("purpose") else 1,known=24 if "structured" in a else 0,
                    novel=0,execute=24,wrong=0)))
        with self.assertRaises(ValueError):
            summarize(rows,"Comprehensive")
        for s in range(32):
            for i in range(322-59):
                rows.append(((s,"probes",1,0),f"dummy/{i}",dict(wall=1)))
        r=summarize(rows,"Comprehensive")
        self.assertEqual(list(r["forecast"].values()),[100,100,100,0,100,0,50,100,100,100,-50,0])

    def test_checkpoint(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"pair"
            a45.save(p,"one",[1])
            with patch("m314_store.os.fsync",side_effect=OSError):
                with self.assertRaises(OSError):
                    a45.save(p,"two",[2])
            self.assertEqual(a45.read(p,"one"),[1])
            with self.assertRaises(ValueError):
                a45.read(p,"two")
