import unittest
from a4_tasks import ORDERS,FAMILIES,source,target,tasks,attack,structural,nearest
from a4_active import choose


class AbstractionTests(unittest.TestCase):
    def test_reference(self):
        for i in range(len(FAMILIES)):
            for v in ORDERS:
                self.assertEqual(source(i,v),target(i,v))

    def test_targets_anonymous(self):
        rows,qs,_,values=tasks(105000,1)
        self.assertTrue(all("outcome" not in q for q in qs))
        self.assertFalse({r["input"]["id"] for r in rows}&{q["id"] for q in qs})
        self.assertEqual(len(structural(rows,values,nearest(rows,values))),36)

    def test_attack_has_two_sources(self):
        for kind in ("prediction","replay","derived","shared","selected"):
            self.assertEqual(len({r["root"] for r in attack(1,kind) if r["origin"]=="observed"}),2)

    def test_stop(self):
        for p in ("counter","disagreement","decline"):
            self.assertIsNone(choose(p,{"surviving":[1]},[],[],0,[],0))
