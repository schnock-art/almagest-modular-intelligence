"""Seed-level gates and independent process replay for M3.6."""
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from statistics import mean

GATES = {
    "m3.6.0": ("frequency", "compiler"),
    "m3.6.1": ("risk", "eight"),
    "m3.6.2": ("adaptive", "periodic"),
    "m3.6.3": ("aware", "shared"),
    "m3.6.5": ("import", "local"),
    "m3.6.6": ("special", "identical"),
    "m3.6.7": ("selective", "isolation", "sync"),
    "m3.6.8": ("delegate", "independent"),
    "m3.6": ("delegate", "single", "central"),
    "m3.6-continuity": ("gradual", "simultaneous"),
}


def difference(row, left, right, phase):
    a, b = [row[k]["phases"][phase] for k in (left, right)]
    return sum(x != y for x, y in zip(a["routes"], b["routes"])) / 128


def evaluate(stage, data):
    if len(data) != 5 or len({x["seed"] for x in data}) != 5:
        raise ValueError("need five separate seed clusters")
    rows = [x["rows"] for x in data]
    metrics = {"mean_loss": {k: mean(r[k]["loss"] for r in rows) for k in rows[0]}}
    if stage == "m3.6-controls":
        effects = []
        for r in rows:
            saving = {k: r[k+"_local_6"]["loss"] - r[k+"_6"]["loss"]
                      for k in ("same", "diverse")}
            effects.append(saving["diverse"] - saving["same"])
        errors = sum(r[k+"_6"]["errors"] for r in rows
                     for k in ("same", "diverse", "same_local", "diverse_local"))
        metrics.update(effects=effects, mean=mean(effects))
        return min(effects) > 0 and not errors, mean(effects) <= 0 or bool(errors), metrics
    if stage == "m3.6.4":
        diffs = [difference(r, "ab", "ba", 2) for r in rows]
        duplicate = all(r["ab"] == r["duplicate"] for r in rows)
        metrics.update(differences=diffs, duplicate=duplicate)
        return duplicate and min(diffs) >= .1, not duplicate or not sum(diffs), metrics
    candidate, *controls = GATES[stage]
    if stage == "m3.6.7":
        controls = [min(controls, key=metrics["mean_loss"].get)]
    passed, failed = True, False
    for k in controls:
        deltas = [r[k]["loss"] - r[candidate]["loss"] for r in rows]
        excess = sum(r[candidate].get("errors", 0) - r[k].get("errors", 0) for r in rows)
        metrics[k] = dict(savings=deltas, mean=mean(deltas), low=min(deltas),
                          high=max(deltas), excess_errors=excess)
        failed |= sum(deltas) <= 0 or excess > 0
        passed &= min(deltas) > 0 and sum(deltas)*20 >= sum(r[k]["loss"] for r in rows)
    if stage == "m3.6.8":
        passed &= all(c["mid"][2] >= 2 for r in rows for c in r[candidate]["cells"][:2])
    return passed and not failed, failed, metrics


def deterministic(value):
    if isinstance(value, dict):
        return {k: deterministic(v) for k, v in value.items() if k != "ns"}
    if isinstance(value, list):
        return [deterministic(v) for v in value]
    return value


def replay(stage):
    from repair import BASE, executable
    home = BASE / stage
    report = json.loads((home / (home / "latest").read_text() / "report.json").read_bytes())
    for item in report["data"]:
        fresh = json.loads(subprocess.check_output([executable(stage), stage, str(item["seed"])]))
        if deterministic(item) != deterministic(fresh):
            raise ValueError((stage, item["seed"]))
    return stage


if __name__ == "__main__":
    from repair import DEVELOPMENT
    # Only untimed verification uses concurrent workers.
    with ThreadPoolExecutor(max_workers=4) as pool:
        print("Replayed", *pool.map(replay, DEVELOPMENT))
