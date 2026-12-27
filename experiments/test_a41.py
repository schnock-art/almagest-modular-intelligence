import unittest
from a41_core import DOMAIN,compatible,evidence,restrict,permits,investigate,retain


class EpistemicTests(unittest.TestCase):
    def test_difference_between_uncertainty_and_conflict(self):
        self.assertEqual(len(DOMAIN),13)
        self.assertEqual(compatible([0,1],[(0,0),(0,1)]),[])
        self.assertEqual(compatible([0,1],[(1,0)]),[0,1])
        self.assertEqual(evidence([(0,1,"a","observation",0)], [0])["status"],"outside_observed_grammar")
        self.assertEqual(evidence([(0,1,"a","observation",0),(0,0,"b","observation",1)], [0,1])["status"],"inconsistent")

    def test_scope(self):
        rows=[([0],True),([2],False)]
        c=restrict(rows)
        self.assertTrue(permits(c,[0]))
        self.assertFalse(permits(c,[1]))
        self.assertFalse(permits(restrict(rows+[([4],True)]),[0]))

    def test_origin(self):
        rows=[(i,0,"a","observation",i) for i in range(13)]
        rows.append((0,1,"other","prediction",1))
        state=evidence(rows,[0,1])
        self.assertEqual(state["roots"],1)
        self.assertEqual(state["status"],"insufficient")
        self.assertTrue(state["dependence_warning"])

    def test_goal(self):
        def forbidden(_):
            raise AssertionError("unnecessary query")
        args=([1,3],[],[1],"counter",forbidden,[1,1])
        self.assertEqual(investigate(*args,goal=0)["stop"],"goal_agreement")
        self.assertEqual(investigate(*args,limit=0)["stop"],"budget")
        self.assertEqual(investigate([1,3],[],[1],"voi",forbidden,[1,1],goal=1,value=0)["stop"],"defer")

    def test_retained_disagreement(self):
        r=[(0,0),(1,0),(2,1),(2,1)]
        self.assertEqual(retain(r,"strategic",2,0),[(2,1),(0,0)])
