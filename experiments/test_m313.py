"""M3.1.3 statistical and reporting regression tests, no production data."""
import unittest
from fractions import Fraction
import m312_evaluate as evaluation
import m312_generator as generator
import m313_pipeline as pipeline
import numpy as np

class NestedBootstrapTests(unittest.TestCase):
    def fixtures(self):
        strata={s:[f"{s}:{j}" for j in range(16)] for s in range(32)}
        grids={g:(0.5,1.0,2.0)[(s*16+j)%3] for s,members in strata.items() for j,g in enumerate(members)}
        return strata,grids

    def test_constant_grid_outcomes_never_omit_fixed_cells(self):
        strata,grids=self.fixtures();groups={g:(1.0,0.0) for members in strata.values() for g in members}
        for grid in (0.5,1.0,2.0):
            result=evaluation.nested_grid_bootstrap(groups,strata,grids,grid=grid,repetitions=10000)
            self.assertEqual(result["undefined_replicates"],0)
            self.assertEqual(result["interval"],[1.0,1.0])
            self.assertEqual(result["estimate"],1.0)

    def test_original_seed_reproduces_reported_omissions(self):
        strata={s:[s*16+j for j in range(16)] for s in range(32)}
        for q,expected in enumerate((551,541,580)):
            groups={g:((1.0,0.0) if g%3==q else None) for members in strata.values() for g in members}
            result=evaluation.paired_bootstrap(groups,strata,repetitions=10000,seed=3112027)
            self.assertEqual(result["undefined_replicates"],expected)
            self.assertIsNone(result["interval"])

    def test_missing_groups_and_insufficient_eligibility(self):
        strata,grids=self.fixtures();groups={g:(1.0,0.0) for members in strata.values() for g in members}
        del groups["1:0"]
        result=evaluation.nested_grid_bootstrap(groups,strata,grids,repetitions=100)
        self.assertEqual(result["reason"],"missing_group_data")
        groups["1:0"]=(1.0,0.0)
        for g in strata[0]:groups[g]=None
        result=evaluation.nested_grid_bootstrap(groups,strata,grids,repetitions=100)
        self.assertEqual(result["reason"],"empty_required_stratum")

    def test_nonfinite_and_missing_observation_count_are_not_dropped(self):
        strata,grids=self.fixtures();groups={g:(1.0,0.0) for members in strata.values() for g in members}
        groups["0:0"]=(float("nan"),0.0)
        self.assertEqual(evaluation.nested_grid_bootstrap(groups,strata,grids,repetitions=10)["reason"],"nonfinite_group_outcome")
        groups["0:0"]=(1.0,0.0)
        counts={g:1 for g in groups};del counts["0:0"]
        self.assertEqual(evaluation.nested_grid_bootstrap(groups,strata,grids,repetitions=10,observation_counts=counts)["reason"],"missing_or_invalid_observation_count")

    def test_near_threshold_slice_uses_exact_truth(self):
        exact=Fraction(10)+Fraction(1,10)+Fraction(1,1<<60)
        row={"truth":False,"exact_separation":str(exact)}
        self.assertFalse(pipeline.slice_predicates()["near"](row))
        self.assertTrue(pipeline.slice_predicates()["away"](row))

    def test_unequal_cell_sizes_preserve_group_weights_and_sparse_missingness(self):
        strata,grids=self.fixtures()
        groups={g:((1.0 if grids[g]==0.5 else 0.0),0.0) for members in strata.values() for g in members}
        result=evaluation.nested_grid_bootstrap(groups,strata,grids,repetitions=1000)
        self.assertAlmostEqual(result["estimate"],171/512)
        self.assertEqual(result["undefined_replicates"],0)
        sparse={g:((1.0,0.0) if g.endswith(":0") else None) for g in groups}
        result=evaluation.nested_grid_bootstrap(sparse,strata,grids,repetitions=1000)
        self.assertGreater(result["undefined_replicates"],0)
        self.assertIsNone(result["interval"])

    def test_cached_draws_match_independent_uncached_algorithm(self):
        strata={s:[f"{s}:{j}" for j in range(6)] for s in range(2)}
        grids={g:(0.5,1.0,2.0)[j%3] for members in strata.values() for j,g in enumerate(members)}
        values={g:(float(j),0.0) for members in strata.values() for j,g in enumerate(members)}
        result=evaluation.nested_grid_bootstrap(values,strata,grids,repetitions=211,seed=123,expected_groups_per_stratum=6)
        rng=np.random.Generator(np.random.PCG64(123));draws=[]
        for members in strata.values():
            total=np.zeros(211)
            for grid in (0.5,1.0,2.0):
                cell=[g for g in members if grids[g]==grid]
                sample=np.array([values[g][0] for g in cell])[rng.integers(0,2,size=(211,2))]
                total+=sample.sum(axis=1)
            draws.append(total/6)
        self.assertEqual(result["interval"],np.quantile(np.mean(draws,axis=0),[0.025,0.975],method="linear").tolist())

    def test_zero_cost_and_fallback_only_success(self):
        invalid={"truth":True,"calibration_deg":[30,2],"rust":{"fallback":True,"target_direction":[[1,0],[1,0]],"float_label":True,"source":{"xy_px":[[1,0],[1,0]]},"raw":"abstain","protected":"below","normalization":"below","known_inverse":"below","uncorrected":"below","model_output":[1,0,1,0]}}
        report=evaluation.summarize([invalid],elapsed_ns=100)
        self.assertEqual(report["routes"]["raw"]["correct"],0)
        self.assertEqual(report["routes"]["protected"]["correct"],1)
        self.assertEqual(report["fallback"],1)
        self.assertEqual(report["ns_per_correct"],100)
        invalid["rust"]["protected"]="abstain"
        self.assertIsNone(evaluation.summarize([invalid],elapsed_ns=100)["ns_per_correct"])

    def test_complete_slice_report_and_missing_group(self):
        groups=[generator.generate_test_group(i) for i in range(544)]
        rows=[]
        for group in groups:
            for v in group["variants"]:
                if v["radius_mode"]!="fixed":continue
                s=v["scene"];truth=v["label"];invalid=truth is None
                decision="abstain" if invalid else ("below" if truth else "at_or_above")
                feature=None if invalid else [[1.0,0.0],[1.0,0.0]]
                rust={"target_direction":feature,"model_output":None if invalid else [1,0,1,0],"candidate":[1,0,1,0],"inverse_features":feature,"uncorrected_features":feature,"source":{"xy_px":[[1,0],[1,0]]},"fallback":not invalid,"raw":"abstain","protected":decision,"normalization":decision,"known_inverse":decision,"uncorrected":decision,"constant":"at_or_above","float_label":truth}
                rows.append({"group_id":group["group_id"],"variant":s["variant"],"truth":truth,"exact_separation":group["exact_separation"],"resolution":s["resolution_px"],"noise":s["noise_bound_per_axis_px"],"grid":s["quantization_px"],"calibration_deg":[0,0],"rust":rust})
        rows[0]["rust"]["model_output"]=[0,1,1,0]
        report=pipeline.analyze_model(rows,groups,mode="quantized",repetitions=100)
        self.assertEqual(report["status"],"ok")
        self.assertGreater(report["slices"]["all_labelled"]["mean_model_angular_error_deg"],0)
        self.assertEqual(report["slices"]["all_labelled"]["mean_protected_angular_error_deg"],0)
        for name in ("quantization_0.5","quantization_1.0","quantization_2.0"):
            interval=report["slices"][name]["paired_intervals"]["protected_vs_normalization_correct"]
            self.assertEqual(interval["interval"],[0.0,0.0])
            self.assertEqual(interval["undefined_replicates"],0)
        control=__import__("copy").deepcopy(report)
        group_id=groups[1]["group_id"]
        control["slices"]["all_labelled"]["feature_group_variants"][group_id]=[0]
        comparison=pipeline.shuffled_feature_interval(report,control,"all_labelled",groups,repetitions=100)
        self.assertEqual(comparison["eligible_groups"],511)
        self.assertIn(group_id,comparison["excluded_group_ids"])
        self.assertEqual(report["slices"]["source_invalid"]["routes"]["protected"]["nonabstentions_on_universal"],0)
        self.assertEqual(pipeline.mapping_gate([report]*5,[report]*5,"source_invalid")["status"],"not_applicable_source_invalid")
        self.assertEqual(pipeline.runtime_gate([report]*5,"source_invalid")["status"],"quality_pass")
        self.assertEqual(pipeline.analyze_model(rows[:-1],groups,mode="quantized",repetitions=10)["reason"],"missing_or_duplicate_boundary_variants")
        self.assertEqual(pipeline.analyze_model(rows[4:],groups,mode="quantized",repetitions=10)["reason"],"missing_or_duplicate_group_variants")

if __name__=="__main__":unittest.main()
