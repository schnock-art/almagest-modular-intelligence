import unittest

from m5_design import jobs,replay,bill


class LifetimeTests(unittest.TestCase):
    def test_scope_determinism(self):
        rows=jobs(99001,"drift")
        self.assertEqual(rows,jobs(99001,"drift"))
        self.assertEqual(len(rows),300)
        self.assertTrue(any(v>0 for _,v,_,_ in rows))

    def test_unobserved_alternative(self):
        x=dict(demand=10,rev=0,setup=2,trial=[10,20],service=[10,1])
        seq=[x]*9
        rows=replay(seq,"evidence")
        self.assertEqual(sum(r[0] for r in rows),1)
        self.assertFalse(any(r[1] for r in rows))
        self.assertEqual(bill(seq,rows)["missed"],9*88)
        self.assertTrue(replay(seq,"periodic")[8][0])
        self.assertTrue(replay([x,dict(x,rev=1,trial=[10,1])],"indefinite")[1][1])

    def test_future_does_not_change_past(self):
        x=dict(demand=10,rev=0,setup=2,trial=[10,20],service=[10,1])
        prefix=[x]*10
        for p in ["context","indefinite","periodic","evidence"]:
            a=replay(prefix,p)
            b=replay(prefix+[dict(x,rev=1,trial=[10,1])],p)
            self.assertEqual([r[:2] for r in a],[r[:2] for r in b[:-1]])

    def test_repricing(self):
        x=dict(demand=1,rev=0,setup=20,trial=[10,5],service=[10,5])
        a,b=replay([x,dict(x,demand=10)],"indefinite")
        self.assertEqual(a[:2],[True,False])
        self.assertEqual(b[:2],[False,True])
