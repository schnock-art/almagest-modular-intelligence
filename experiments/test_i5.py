import unittest
from itertools import product
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
from i5_plan import episode, reference, forecasts
from i5_probes import relations, retain, unpack, memory
from i5_tasks import verify
from i5_report import forecast
import i5


class Contracts(unittest.TestCase):
    def test_all_demands(self):
        for jobs in product((1,2),repeat=8):
            for changes in ([False]*8,[False]*4+[True]+[False]*3):
                model = [(float(j==1),float(c)) for j,c in zip(jobs,changes)]
                optimal = reference(jobs,changes)
                row = episode("eight",jobs,changes,model,100)
                self.assertEqual(row["trace"][-1][1],optimal)
                self.assertLessEqual(row["states"],8*8*10)
                result = episode("eight",jobs,changes,model)
                self.assertEqual(verify(result["trace"],jobs,changes),optimal<=28)

    def test_observations(self):
        model = [(.7,.1)]*8
        first = episode("eight",[1]*8,[False]*8,model)
        other = episode("eight",[1]+[2]*7,[False]+[True]*7,model)
        self.assertEqual(first["trace"][0],other["trace"][0])
        self.assertGreater(forecasts([1]*8,[False]*8,model)[-1][-1],.2)
        with self.assertRaises(ValueError):
            verify([["retrieve",1,1]],[1],[False])

    def test_omissions(self):
        blob = retain(bytes(1000),"anticipate",[1,7,1,1],[0],8)
        self.assertEqual(len(blob),100)
        self.assertEqual(len(unpack(blob)),32)
        with self.assertRaises(ValueError):
            unpack(blob[:-1])
        with self.assertRaises(ValueError):
            unpack(b"I5v1"+bytes(96))
        self.assertEqual(memory(400)["rows"]["full"],[1]*5)

    def test_bridge(self):
        for seed in [100,101]:
            rows = relations(seed)
            self.assertEqual(len(rows),60)
            for _,f,spread,valid,q,needed,r in rows:
                self.assertEqual(q,needed)
                self.assertEqual(r["purpose"],valid)
                if f=="distractor":
                    self.assertEqual(valid,not spread)
                    self.assertFalse(r["inferred"])

    def test_signed(self):
        from collections import defaultdict
        values = defaultdict(int,{"time/adaptive":3,"time/compiled":2,"D":.04})
        self.assertEqual(forecast(values)["F10"],-50)
        self.assertIsNone(forecast(values)["F12"])

    def test_manifest_and_resume_mock(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            def run(mode):
                with patch.object(sys,"argv",["i5",mode,"Smoke",tmp,"2","32"]):
                    i5.main()
            with patch.object(i5,"measure",side_effect=[{},RuntimeError("interrupted")]), \
                 patch.object(i5,"audit_cell",return_value=[]),patch.object(i5,"counter",return_value=None), \
                 patch("i5_report.summarize",side_effect=lambda *_:dict(errors={},unsafe=0)):
                with self.assertRaisesRegex(RuntimeError,"interrupted"):
                    run("Run")
                cell = root/"Smoke"/"00000.cell"
                before = cell.read_bytes()
                with patch.object(i5,"measure",return_value={}) as worker:
                    run("Resume")
                    worker.assert_called_once()
                self.assertEqual(cell.read_bytes(),before)
                run("Audit")
                cell.write_bytes(before[:-1])
                with self.assertRaises(Exception):
                    run("Audit")


if __name__=="__main__":
    unittest.main()
