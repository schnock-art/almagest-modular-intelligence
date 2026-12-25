"""Compact summaries and optional deterministic equality with M3.1.3."""
from collections import Counter, defaultdict
import json
import statistics

from m313_verify_rehearsal_archive import SEALED_LIST_SHA256
from m314_store import digest, encode, read


def archived(directory, name):
    checksums = (directory / "archive-checksums.json").read_bytes()
    if digest(checksums) != SEALED_LIST_SHA256:
        raise ValueError("rehearsal archive checksum list mismatch")
    payload = (directory / name).read_bytes()
    if digest(payload) != json.loads(checksums)[name]:
        raise ValueError("rehearsal archive file mismatch: " + name)
    return json.loads(payload)


def deterministic(record):
    """Strip only measured values and decisions that explicitly depend on timing."""
    if "analysis" in record:
        for key in ("timing", "model_loading_ns", "preparation_ns"):
            del record[key]
        for s in record["analysis"]["slices"].values():
            for route in s["routes"].values():
                del route["cost_per_correct"]
    else:
        del record["overall_runtime"]
        for s in record["slices"].values():
            del s["runtime"]
    return encode(record)


def summarize(records, comparisons, reference=None):
    counts, times = Counter(), defaultdict(list)
    checked, runtime_changes = 0, []
    for condition, sources in records.items():
        original = {}
        if reference:
            data = archived(reference, condition + ".json")
            if (data["conditions"] != [condition] or not data["test_only"] or
                    len(data["results"]) != 40 or len(data["gates"]) != 4):
                raise ValueError("incomplete reference")
            original = {r["artifact"]: r for r in data["results"]}
            original.update({(g["family"], g["objective"]): g for g in data["gates"]})
        for source in sources:
            record = read(*source)
            a = record["analysis"]
            counts["models"] += 1
            counts["shuffled" if record["shuffled"] else "paired"] += 1
            counts["boundary_attempts"] += a["boundary_attempts"]
            counts["boundary_float_disagreements"] += len(a["boundary_float_truth_disagreements"])
            for s in a["slices"].values():
                counts["slices"] += 1
                for interval in s["paired_intervals"].values():
                    counts["decision_interval_" + interval["status"]] += 1
            if not record["shuffled"]:
                for route, timing in record["timing"].items():
                    times[record["family"] + "__" + route].append(timing["median_ns"])
            if reference:
                key = record["artifact"]
                if deterministic(record) != deterministic(original.pop(key)):
                    raise ValueError("deterministic analysis mismatch: " + key)
                checked += 1
        for source in comparisons[condition]:
            gate = read(*source)
            for kind in ("overall_mapping", "overall_runtime"):
                counts[kind + "_" + gate[kind]] += 1
            if reference:
                key = (gate["family"], gate["objective"])
                old = original.pop(key)
                changed = [name for name, s in gate["slices"].items()
                           if old["slices"][name]["runtime"] != s["runtime"]]
                if changed or gate["overall_runtime"] != old["overall_runtime"]:
                    runtime_changes.append(dict(condition=condition, family=key[0], objective=key[1],
                                                slices=changed, before=old["overall_runtime"],
                                                after=gate["overall_runtime"]))
                if deterministic(gate) != deterministic(old):
                    raise ValueError(f"deterministic gate mismatch: {condition} {key}")
        if original:
            raise ValueError("unmatched reference records")
    return dict(counts=dict(counts), median_ns={k: statistics.median(v) for k,v in times.items()},
                reference_models_matched=checked, runtime_gate_changes=runtime_changes)
