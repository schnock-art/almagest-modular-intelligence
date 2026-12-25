"""Paired M3.7 gates and fresh-process verification."""
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from statistics import mean

from development import deterministic
from repair import BASE, KNOWLEDGE, executable

CONTRASTS = [
    ("compact", "retain"), ("capability", "isolated"), ("exact", "none"),
    ("selected", "independent"), ("compose", "isolated"), ("inherit", "reset"),
    ("cache", "independent"), ("delegate", "repository", "planner"),
    ("protect", "pooled"), ("protect", "uniform"), ("adaptive", "lifelong", "planner"),
    ("exchange", "none"), ("teach", "none")
]


def audit(index, row):
    for name, arm in row.items():
        bill = arm["bill"]
        total = sum(bill[k] for k in ("obs", "fit", "work", "validation", "storage",
                                      "planning", "maintenance", "transport"))
        total += 500*bill["refused"] + 1000*bill["wrong"]
        if total != arm["loss"]:
            raise ValueError(f"invalid ledger {name}")
        if 6 <= index <= 10:
            cells = arm["cells"]
            for key in ("loss", "correct", "bytes"):
                if sum(c[key] for c in cells) != (total if key == "loss" else bill[key]):
                    raise ValueError(f"invalid network {name} {key}")
            for c in cells:
                if sum(p[0] for p in c["phases"]) != c["loss"] or any(
                        p[2] > 12 or p[3] > 18 for p in c["phases"]):
                    raise ValueError("phase or capacity mismatch")
        if index == 5 and sum(p[2] for p in arm["cells"]) != total:
            raise ValueError("generation mismatch")
    if index == 11:
        if row["reset"]["bill"]["refused"] != 144 or any(
                arm["cells"]["erased"] for arm in row.values()):
            raise ValueError("reset leaked state")


def evaluate(stage, data):
    i = KNOWLEDGE.index(stage)
    if [d["seed"] for d in data] != list(range(39001+100*i, 39006+100*i)):
        raise ValueError("wrong seed cluster")
    rows = [d["rows"] for d in data]
    for row in rows:
        audit(i, row)
    candidate, *controls = CONTRASTS[i]
    loss = {k: mean(r[k]["loss"] for r in rows) for k in rows[0]}
    if i == 7:
        controls = [min(controls, key=loss.get)]
    metrics = dict(candidate=candidate, loss=loss, paired={})
    passed, failed = True, False
    for control in controls:
        savings = [r[control]["loss"] - r[candidate]["loss"] for r in rows]
        errors = sum(r[candidate]["bill"]["wrong"] - r[control]["bill"]["wrong"] for r in rows)
        metrics["paired"][control] = dict(savings=savings, mean=mean(savings),
                                          low=min(savings), high=max(savings), excess=errors)
        failed |= sum(savings) <= 0 or errors > 0
        passed &= min(savings) > 0 and sum(savings)*20 >= sum(r[control]["loss"] for r in rows)
    if i == 2:
        failed |= any(a["bill"]["wrong"] for r in rows for a in r.values())
    return passed and not failed, failed, metrics


def latest(stage):
    home = BASE / stage
    directory = home / (home / "latest").read_text()
    return directory.name, json.loads((directory / "report.json").read_bytes())


def replay(stage):
    _, report = latest(stage)
    passed, failed, metrics = evaluate(stage, report["data"])
    verdict = "reject" if failed else "accept" if passed else "inconclusive"
    if metrics != report["metrics"] or verdict != report["verdict"]:
        raise ValueError("changed summary")
    for item in report["data"]:
        fresh = json.loads(subprocess.check_output([executable(stage), stage, str(item["seed"])]))
        if deterministic(item) != deterministic(fresh):
            raise ValueError((stage, item["seed"]))
    return stage


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=4) as pool:
        print("Verified", *pool.map(replay, KNOWLEDGE))
