"""Isolated worker functions. Only paths and small identities cross process boundaries."""
from collections import OrderedDict
from contextlib import contextmanager
import pickle
import time

import m313_pipeline as pipeline
from m312_evaluate import nested_grid_bootstrap
from m314_measure import design, REPS
from m314_store import read, save


class BootstrapCache:
    """Exact input memoisation, bounded per worker. No persisted pickle data."""
    def __init__(self, limit=512):
        self.entries = OrderedDict()
        self.limit = limit
        self.hits = self.misses = 0

    def __call__(self, groups, strata, grid_by_group, **options):
        # Keep both operands, exclusions, counts and ordering, including invalid inputs.
        key = pickle.dumps((groups, strata, grid_by_group, options), protocol=5)
        if key in self.entries:
            self.hits += 1
            self.entries.move_to_end(key)
            return self.entries[key]
        self.misses += 1
        result = nested_grid_bootstrap(groups, strata, grid_by_group, **options)
        self.entries[key] = result
        if len(self.entries) > self.limit:
            self.entries.popitem(last=False)
        return result


@contextmanager
def cached_pipeline():
    # Each spawned worker runs one job at a time. Keep the frozen module unchanged
    # on disk and restore its bindings even if validation fails.
    bootstrap, error, pointer = pipeline.nested_grid_bootstrap, pipeline._error, pipeline._pointer_errors
    cache = BootstrapCache()
    values = {}

    def cached_error(row, field):
        key = (id(row), field)
        if key not in values:
            values[key] = error(row, field)
        return values[key]

    def cached_pointer(row):
        key = (id(row), None)
        if key not in values:
            values[key] = pointer(row)
        return values[key]

    try:
        pipeline.nested_grid_bootstrap = cache
        pipeline._error = cached_error
        pipeline._pointer_errors = cached_pointer
        yield cache
    finally:
        pipeline.nested_grid_bootstrap = bootstrap
        pipeline._error = error
        pipeline._pointer_errors = pointer


def analyze(measurement):
    record = measurement["record"]
    medians = {name: {route: stats["median_ns"] for route, stats in routes.items()}
               for name, routes in measurement["slices"].items()}
    result = pipeline.analyze_model(measurement["rows"], design(),
                                    mode=record["condition"].split("__")[-1],
                                    repetitions=REPS, slice_timings=medians)
    if result["status"] != "ok":
        raise ValueError(f"incomplete design for {record['artifact']}")
    return dict(record, analysis=result)


def compare(records):
    """One condition, family and objective. Preserve manifest order within both arms."""
    first = records[0]
    fields = ("condition", "family", "objective")
    if any(any(r[f] != first[f] for f in fields) for r in records):
        raise ValueError("incompatible comparison records")
    paired = [r["analysis"] for r in records if not r["shuffled"]]
    shuffled = [r["analysis"] for r in records if r["shuffled"]]
    if len(paired) != 5 or len(shuffled) != 5:
        raise ValueError("need five paired and five shuffled records")
    identity = first["condition"].startswith("identity__")
    slices = {}
    for name in paired[0]["slices"]:
        mapping = ({"status": "not_applicable_identity"} if identity else
                   pipeline.mapping_gate(paired, shuffled, name))
        comparisons = []
        for pi, p in enumerate(paired):
            for si, s in enumerate(shuffled):
                entry = dict(paired_seed_index=pi, shuffled_seed_index=si)
                for key, route in (("raw_interval", "model"), ("protected_interval", "protected")):
                    entry[key] = pipeline.shuffled_feature_interval(
                        p, s, name, design(), repetitions=REPS, route=route)
                comparisons.append(entry)
        slices[name] = dict(mapping=mapping, runtime=pipeline.runtime_gate(paired, name),
                            paired_vs_shuffled_feature_intervals=comparisons)

    def overall(kind):
        if identity and kind == "mapping":
            return "not_applicable_identity"
        excluded = {"not_applicable_identity", "not_applicable_source_invalid", "quality_pass"}
        states = [s[kind]["status"] for s in slices.values() if s[kind]["status"] not in excluded]
        if not states or "inconclusive" in states:
            return "inconclusive"
        return "pass" if all(x == "pass" for x in states) else "fail"

    return {**{f: first[f] for f in fields}, "slices": slices,
            "overall_mapping": overall("mapping"), "overall_runtime": overall("runtime")}


def worker(job):
    stage, inputs, output = job
    start = time.perf_counter()
    with cached_pipeline() as cache:
        if stage == "analysis":
            value = analyze(read(*inputs[0]))
        elif stage == "comparison":
            value = compare([read(*src) for src in inputs])
        else:
            raise ValueError("unknown analysis stage")
    checksum = save(*output, value)
    return checksum, dict(seconds=time.perf_counter()-start, hits=cache.hits, misses=cache.misses)
