"""R51 development controls only."""
import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import m6
import r51
from r51_check import check,observations
from r51_report import summarize,WINNER


class Controls(unittest.TestCase):
    def test_schedules(self):
        used=set()
        for profile,size in r51.BLOCKS.items():
            seeds={q[0] for q,_ in r51.cells(profile)}
            self.assertEqual(len(seeds),size)
            self.assertFalse(used&seeds)
            used.update(seeds)
        self.assertNotEqual(observations(230000),observations(230001))
        self.assertEqual(sum(observations(230000))%181,sum(observations(230001))%181)

    def test_forecasts(self):
        rows=[]
        for s in range(32):
            for kind,arms,n in [("shift",["valid","cost","lru"],1000),
                                ("cheap",["fixed","lru"],1000),
                                ("season",["fixed","lru","all"],1000),
                                ("hetero",["adaptive",WINNER],1000),
                                ("restore",["selective","full"],1),
                                ("experience",["archived","inaccessible"],64)]:
                for a in arms:
                    rows.append(((s,kind,n,4,16),a,dict(errors=0,
                       wall=120 if a=="adaptive" else 50 if a in ("valid","fixed") else 100,
                       obsolete_ns_bytes=0 if a=="valid" else 10,avg_bytes=10 if a=="all" else 4,
                       sparse=80 if a=="selective" else 100,good=8,illegal=0,correct=64,
                       revised=int(a=="archived"))))
        out=summarize(rows,"Comprehensive")
        for actual,expected in zip(out["forecast"].values(),[50,100,50,50,50,60,100,0,20,-20,100,100],strict=True):
            self.assertAlmostEqual(actual,expected)
        self.assertEqual([x["supported"] for x in out["decisions"]],[True,True,True,False])
        rows[0][2]["errors"]=1
        rows.pop()
        bad=summarize(rows,"Comprehensive")["forecast"]
        self.assertIsNone(bad["F01"])
        self.assertIsNone(bad["F12"])

    def test_atomic(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"trial"
            r51.save(p,"one",{"old":1})
            with patch("m314_store.os.fsync",side_effect=OSError):
                with self.assertRaises(OSError):
                    r51.save(p,"two",{})
            self.assertEqual(r51.read(p,"one"),{"old":1})
            with self.assertRaises(ValueError):
                r51.read(p,"different")

    def test_m6_reference(self):
        with tempfile.TemporaryDirectory() as d,m6.launch() as old,r51.process(Path(d)) as new:
            for kind in ("shift","mixed"):
                for arm in ("lru","cost","selective"):
                    q=dict(kind=kind,arm=arm,seed=181,n=1000,cap=4)
                    baseline=m6.rpc(old,q)
                    candidate=m6.rpc(new,dict(q,cold=16))
                    self.assertEqual(baseline["answers"],[r[0] for r in candidate["trace"]])
                    self.assertEqual(baseline["hits"],sum(r[1]==1 for r in candidate["trace"]))
                    self.assertEqual(len(baseline["evicted"]),sum(r[4]>=0 for r in candidate["trace"]))
            old.stdin.close()
            new.stdin.close()

    def test_oracle_and_recovery(self):
        for kind in ("restore","hetero","experience"):
            with tempfile.TemporaryDirectory() as d:
                p=Path(d)
                plan=next(plan for plan in r51.cells("Smoke") if plan[0][1]==kind)
                data=r51.measure(plan,p)
                rows=r51.audit_cell(plan,data,p)
                for _,a,r in rows:
                    if a!="blind":
                        self.assertEqual(r["errors"],0)
                    else:
                        self.assertGreater(r["illegal"],0)
                if kind=="restore":
                    damaged=copy.deepcopy(data["selective"])
                    damaged["events"][7]["answers"][plan[0][0]%8]=1
                    self.assertGreater(check(plan[0],"selective",damaged)["errors"],0)
                    retry=r51.invoke(p,dict(kind="restore",arm="selective",seed=plan[0][0],n=1,cap=4,cold=16))
                    self.assertEqual(check(plan[0],"selective",retry)["good"],8)
                    (p/"bad").write_bytes(b"fault")
                    with self.assertRaises(ValueError):
                        r51.audit_cell(plan,data,p)
                if kind=="hetero":
                    data["valid"]["trace"][0][2]+=1
                    with self.assertRaises(ValueError):
                        r51.audit_cell(plan,data,p)
                if kind=="experience":
                    self.assertEqual(data["archived"]["answers"],data["inaccessible"]["answers"])
                    self.assertIsNone(data["inaccessible"]["revision"])
                    self.assertFalse(list((p/"inaccessible").iterdir()))
