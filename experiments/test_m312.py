"""Tests use only the isolated M3.1.2 test namespace and seed."""
import copy
from fractions import Fraction
import json
import math
import pathlib
import tempfile
import unittest

import m311_verify_archive as archive
import m312_generator as gen
import m312_evaluate as evaluate

class SupplementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest,cls.records=archive.verify_archive()

    def test_namespace_seal_strata_and_exact_boundary(self):
        self.assertEqual(gen.unit_from_raw(0),Fraction(1,1<<53))
        self.assertEqual(gen.unit_from_raw((1<<64)-1),1-Fraction(1,1<<53))
        with self.assertRaises(PermissionError):gen.generate_production_group(0)
        groups=[gen.generate_test_group(16*i) for i in range(32)]
        self.assertEqual(groups[0]["exact_separation"],"895473156249365417/90071992547409920")
        self.assertEqual({g["stratum"] for g in groups},set(range(32)))
        self.assertEqual(sum(g["class"]=="below" for g in groups),16)
        for g in groups:
            self.assertTrue(g["group_id"].startswith(gen.TEST_NAMESPACE))
            self.assertEqual(g["raw_draw_count"],16)
            self.assertEqual(len(g["variants"]),8)
            self.assertEqual(Fraction(g["exact_separation"])<10,g["class"]=="below")
            self.assertEqual(sum(v["label"] is None for v in g["variants"]),2)
            self.assertEqual(g,gen.generate_test_group(g["index"]))
        panel=gen.generate_test_group(512)
        self.assertEqual(Fraction(panel["exact_separation"]),10)
        self.assertTrue(all(v["label"] is False for v in panel["variants"] if v["label"] is not None))
        panel_rows=evaluate.evaluate_test_group(panel,"identity__fixed__continuous",self.manifest)
        self.assertTrue(all(row["truth"] is False for row in panel_rows if row["truth"] is not None))

    def test_rust_endpoints_collision_and_invalid(self):
        group=gen.generate_test_group(0)
        rows=evaluate.evaluate_test_group(group,"identity__fixed__quantized",self.manifest)
        self.assertEqual(len(rows),4)
        self.assertIsNone(rows[3]["truth"])
        self.assertEqual(rows[3]["rust"]["protected"],"abstain")
        self.assertIsNone(rows[3]["rust"]["target_direction"])
        self.assertEqual(rows[0]["rust"]["source"]["xy_px"],rows[1]["rust"]["source"]["xy_px"])
        stats=evaluate.summarize(rows)
        self.assertGreater(stats["observation_collisions"],0)
        self.assertIsNone(stats["ns_per_correct"])
        foreign=copy.deepcopy(group);foreign["namespace"]=gen.PRODUCTION_NAMESPACE
        with self.assertRaises(ValueError):evaluate.evaluate_test_group(foreign,"identity__fixed__quantized",self.manifest)

    def test_group_bootstrap_and_empty(self):
        groups={"a":(1.0,0.0),"b":(0.0,0.0),"c":(1.0,0.0),"d":(1.0,0.0)}
        strata={0:["a","b"],1:["c","d"]}
        result=evaluate.paired_bootstrap(groups,strata,repetitions=100,seed=42,expected_groups_per_stratum=2)
        self.assertEqual(result["estimate"],0.75)
        self.assertEqual(result,evaluate.paired_bootstrap(groups,strata,repetitions=100,seed=42,expected_groups_per_stratum=2))
        self.assertIsNone(evaluate.paired_bootstrap({"a":None},{0:["a"]},repetitions=3,expected_groups_per_stratum=1)["interval"])

    def test_explicit_conflicting_quantized_fixture(self):
        group=gen.generate_test_group(1)
        for v in group["variants"]:
            scene=v["scene"]
            scene["radius_px"]=[32.0,32.0]
            scene["noise_px"]=[[0.0,0.0],[0.0,0.0]]
            scene["noise_bound_per_axis_px"]=0.0
            scene["quantization_px"]=1.0
            angle=9.95 if scene["variant"]%2==0 else 10.05
            scene["angle_rad"]=[0.0,math.radians(angle)]
            v["label"]=angle<10
        rows=evaluate.evaluate_test_group(group,"identity__fixed__quantized",self.manifest)
        self.assertEqual(rows[0]["rust"]["source"]["xy_px"],rows[1]["rust"]["source"]["xy_px"])
        self.assertTrue(rows[0]["truth"]);self.assertFalse(rows[1]["truth"])
        self.assertGreater(evaluate.summarize(rows)["conflicting_collisions"],0)

    def test_archive_manifest_and_metadata_tampering(self):
        item=copy.deepcopy(self.manifest["artifacts"][0]);item["calibration_max_per_pointer_deg"][0]+=1
        with self.assertRaises(ValueError):archive.load_bound_model(archive.DEFAULT_ARCHIVE,item)
        doc=json.loads((archive.DEFAULT_ARCHIVE/"target-m31"/"development-results.json").read_text(encoding="utf-8"))
        doc["results"][0]["calibration_max_per_pointer_deg"][0]+=1
        with self.assertRaises(ValueError):archive.bind_records(self.manifest,doc)
        with tempfile.TemporaryDirectory() as tmp:
            path=pathlib.Path(tmp);(path/"m3.1-selection.json").write_text("{}",encoding="utf-8")
            with self.assertRaises(ValueError):archive.verify_archive(path)

if __name__=="__main__":unittest.main()
