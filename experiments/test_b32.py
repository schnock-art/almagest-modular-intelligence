# SPDX-License-Identifier: MPL-2.0
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import b32
import b222
from b32_panels import planning, frontier, english, anticipation
from b32_score import score, aggregate
from b32_audit import audit


class Examination(unittest.TestCase):
    def test_endpoints(self):
        r = planning(32,None)
        audit('planning',r)
        self.assertIn('F10',score('planning',r))
        r['rows'][0]['model'][0][0] ^= 1
        with self.assertRaises(ValueError):
            audit('planning',r)

    def test_fresh(self):
        ranges = []
        for profile in b32.PROFILES[1:]:
            for cohort in (0,79):
                seeds = b32.manifest('english',profile,cohort)['seeds']
                self.assertLess(seeds[-1],10000000)
                ranges.append(set(seeds))
        self.assertEqual(sum(map(len,ranges)),len(set.union(*ranges)))

    def test_goals(self):
        r = english(33,None)
        audit('english',r)
        self.assertEqual(score('english',r)['binding'],1)
        r['rows'][2]['gold']='wrong'
        with self.assertRaises(ValueError):
            audit('english',r)

    def test_rates(self):
        rows = [dict(recovered=0,eligible=0,slow=100,fast=10,timing_valid=1,grid=0,adaptive=2)]
        self.assertFalse(aggregate(rows,False)['forecast'])
        self.assertEqual(aggregate(rows,True)['forecast'],dict(F04=None,F08=10,F11=None))
        rows.append(dict(recovered=1,eligible=2,slow=200,fast=90,timing_valid=1,grid=4,adaptive=4))
        self.assertEqual(aggregate(rows,True)['forecast'],dict(F04=50,F08=3,F11=50))

    def test_budget(self):
        r = frontier(34,None)
        score('frontier',r)
        r['adaptive'][0].append(True)
        with self.assertRaises(ValueError):
            score('frontier',r)

    def test_retention(self):
        r = anticipation(3,None)
        self.assertFalse(any(v for k,v in score('anticipation',r).items() if k.endswith('/wrong')))

    def test_guard(self):
        with self.assertRaises(ValueError):
            b32.private(b32.ROOT/'target')

    def test_recovery(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            a = SimpleNamespace(root=Path(tmp),profile='Smoke',cohort=0,mode='Run',seconds=0,mib=5,reserve=0)
            b32.run(a,'frontier')
            self.assertFalse(list(a.root.rglob('*.cell')))
            a.mode,a.seconds='Resume',60
            b32.run(a,'frontier')
            a.mode='Audit'
            with patch.dict(b32.PANELS,frontier=None):
                b32.run(a,'frontier')
                path = next(a.root.rglob('*.cell'))
                path.write_bytes(path.read_bytes()[:-1])
                with self.assertRaises(ValueError):
                    b32.run(a,'frontier')

    def test_review(self):
        calls = []
        def infer(query,draw):
            calls.append((query,draw))
            return dict(done_reason='stop',response='same')
        items = list(b222.controls())
        r = b222.evaluate(items,SimpleNamespace(infer=infer),float('inf'))
        self.assertEqual(len(calls),3*len(items))
        self.assertNotEqual(calls[3][0],calls[4][0])
        self.assertEqual(calls[3][0],calls[5][0])
        self.assertFalse(b222.metrics(r)['criteria'])
        self.assertLess(b222.interval(0,300)[1],.02)

    def test_blind(self):
        panel = dict(Calibration=[next(b222.controls())],Heldout=[])
        row, = b222.blind(panel)
        self.assertEqual(set(row),{'text','context','reference','id'})
        label = dict(reviewer='A',blind=True,labels={row['id']:'same'})
        with self.assertRaises(ValueError):
            b222.validate(panel,[label,label])
        b222.validate(panel,[label,dict(label,reviewer='B')])

    def test_no_admission(self):
        rows = [dict(gold=k,forward=k,reverse=k,repeat=k,protected=True)
                for k in b222.LABELS for _ in range(300)]
        self.assertTrue(b222.metrics(rows)['criteria'])
        rows[300]['forward']='same'
        self.assertFalse(b222.metrics(rows)['criteria'])
        rows[0]['forward']='unresolved'
        self.assertLess(b222.metrics(rows)['balanced'],100)


if __name__=='__main__':
    unittest.main()
