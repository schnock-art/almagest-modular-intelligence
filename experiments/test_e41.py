import unittest
from e41_online import Profile, search, RULES


class Online(unittest.TestCase):
    def test_prefix(self):
        prefix=[((100,25),(100,30),True)]*6
        for rule in RULES:
            def run(suffix):
                return search(rule,prefix+suffix,100,.2,1,2)
            a=run([])
            b=run([((100,900),(100,900),True)])
            self.assertEqual(a["actions"],b["actions"][:6])
            self.assertLessEqual(b["trials"],2)

    def test_protection(self):
        s=search("always",[((90,5),(90,1),False)],30,0,1,1)
        self.assertEqual(s["wasted"],95)
        self.assertFalse(s["actions"][0][2])
        self.assertEqual(s["total"]-s["ns"],185)

    def test_stable(self):
        model=Profile("adaptive",5)
        self.assertFalse(any(model.update(5) for _ in range(24)))
        self.assertTrue(model.update(15))
        self.assertEqual(model.value,15)

    def test_brief_demand(self):
        s=search("information",[((100,1),(100,1),True)],2,.9,1,1)
        self.assertEqual(s["trials"],0)

    def test_cluster_resampling(self):
        from e41_review import ci
        self.assertEqual(ci([1,3,4],[2,6,8],primary=True),[.5,.5,.5])

    def test_independent_margins(self):
        from e41_review import local
        q=dict(rank=["b","a"],blocks=[dict(base=100,a=20,b=80)]*2)
        self.assertEqual(local(q)[0],"a")
        q["blocks"][1]["a"]=120
        self.assertIsNone(local(q)[0])
