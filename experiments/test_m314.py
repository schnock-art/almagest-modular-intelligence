"""Fast controller regressions, using temporary folders and synthetic data only."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import experiment
import m313_pipeline as baseline
import m314_analysis as analysis
from m314_store import atomic, encode, exclusive, read, save


class RunnerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        args = patch.multiple(experiment, BASE=self.directory, LOCK=self.directory/"lock")
        args.start()
        self.addCleanup(args.stop)

    def cli(self, *args):
        with patch("sys.argv", ["experiment", *args]):
            return experiment.main()

    def test_checkpoint_restart_and_corruption(self):
        item = self.directory / "model.z"
        checksum = save(item, "first", {"model": 4})
        self.assertEqual(checksum, read(item, "first", verify_only=True))
        with self.assertRaisesRegex(ValueError, "incompatible"):
            read(item, "changed")
        atomic(item.with_suffix(".partial"), b"uncommitted")
        self.assertEqual(read(item, "first"), {"model": 4})
        item.write_bytes(item.read_bytes()[:-1])
        with self.assertRaisesRegex(ValueError, "corrupt"):
            read(item, "first")

    def test_status_after_abrupt_exit(self):
        with exclusive(experiment.LOCK):
            experiment.Progress(self.directory, 2)
            self.assertEqual(experiment.status(self.directory)["status"], "running")
            with self.assertRaises(RuntimeError):
                with exclusive(experiment.LOCK):
                    self.fail("two writers admitted")
        self.assertEqual(experiment.status(self.directory)["status"], "interrupted")

    def test_failure_resume_and_no_stale_success(self):
        self.assertEqual(self.cli("status")["status"], "not_started")
        with patch.object(experiment, "run", side_effect=RuntimeError("failed test")):
            with self.assertRaisesRegex(RuntimeError, "failed test"):
                self.cli("run", "--condition", "identity__fixed__continuous")
        self.assertEqual(self.cli("status")["status"], "failed")
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.cli("run")
        with self.assertRaisesRegex(ValueError, "no complete"):
            self.cli("report")
        with patch.object(experiment, "run", return_value={"ok": True}) as mock:
            self.assertTrue(self.cli("resume", "--workers", "1")["ok"])
            _, config, progress = mock.call_args.args
            self.assertEqual(config["condition"], "identity__fixed__continuous")
            self.assertEqual(progress.state["workers"], 1)

    def test_invalid_condition_does_not_reserve_id(self):
        with self.assertRaisesRegex(ValueError, "unknown condition"):
            self.cli("run", "--condition", "invalid")
        self.assertFalse((self.directory / experiment.VERSION / "run-default" / "config.json").exists())

    def test_modified_report_refused(self):
        directory = self.directory / experiment.VERSION / "run-default"
        atomic(directory/"report.json", encode({"changed": True}))
        atomic(directory/"status.json", encode({"status": "complete", "report_sha256": "wrong"}))
        with self.assertRaisesRegex(ValueError, "checksum"):
            self.cli("report")

    def test_cache_preserves_counts_order_and_invalid_outcomes(self):
        strata = {0: list(range(16))}
        grids = {i: (0.5, 1.0, 2.0)[i % 3] for i in range(16)}
        values = {i: (float(i), 0.0) for i in range(16)}
        cache = analysis.BootstrapCache(limit=2)
        opts = dict(repetitions=100, observation_counts={i: 1 for i in values})
        for _ in range(2):
            self.assertEqual(cache(values, strata, grids, **opts),
                             baseline.nested_grid_bootstrap(values, strata, grids, **opts))
        self.assertEqual(cache.hits, 1)
        opts["observation_counts"][0] = 2
        self.assertEqual(cache(values, strata, grids, **opts)["eligible_observations"], 17)
        strata[0].reverse()
        self.assertEqual(cache(values, strata, grids, **opts),
                         baseline.nested_grid_bootstrap(values, strata, grids, **opts))
        values[0] = (float("nan"), 0.0)
        self.assertEqual(cache(values, strata, grids, **opts)["reason"], "nonfinite_group_outcome")
        values[0] = None
        self.assertEqual(cache(values, strata, grids, **opts)["excluded_group_ids"], [0])
        self.assertEqual(len(cache.entries), 2)
        self.assertEqual(cache.hits, 1)

    def test_worker_bindings_restored_after_exception(self):
        original = baseline.nested_grid_bootstrap, baseline._error, baseline._pointer_errors
        with self.assertRaises(ValueError):
            with analysis.cached_pipeline():
                analysis.compare([dict(condition="test", family="a", objective="b",
                                       shuffled=False, analysis={})])
        self.assertEqual(original, (baseline.nested_grid_bootstrap, baseline._error,
                                    baseline._pointer_errors))

    def test_manifest_and_unknown_conditions(self):
        artifacts = [dict(condition=str(i)) for i in range(16) for _ in range(40)]
        self.assertEqual(len(experiment.plan(artifacts, None)), 16)
        self.assertEqual(len(experiment.plan(artifacts, "3")["3"]), 40)
        with self.assertRaises(ValueError):
            experiment.plan(artifacts, "production")
        with self.assertRaises(ValueError):
            experiment.plan(artifacts[:-1], None)


if __name__ == "__main__":
    unittest.main()
