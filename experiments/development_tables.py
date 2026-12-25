"""Render M3.6 seed summaries to stdout without changing stored reports."""
import json
from statistics import mean, median

from development import difference, evaluate
from repair import BASE, DEVELOPMENT


def table(head, lines):
    print("| " + " | ".join(head) + " |")
    print("|" + "---|"*len(head))
    for line in lines:
        print("| " + " | ".join(str(round(x, 3)) if isinstance(x, float)
                                 else str(x) for x in line) + " |")
    print()


def population(rows, stage):
    def stats(k):
        groups = [r[k]["cells"] for r in rows]
        def total(field):
            return mean(sum(c["bill"][field] for c in group) for group in groups)
        for row, group in zip(rows, groups):
            assert row[k]["loss"] == sum(c["loss"] for c in group)
            for cell in group:
                b = cell["bill"]
                assert cell["loss"] == sum(b[f] for f in
                    ("training", "work", "planning", "validation", "communication",
                     "maintenance")) + 200*b["errors"]
                assert sum(p[0] for p in cell["phases"]) == cell["loss"]
                assert sum(cell["load"]) * 4 <= b["work"]
                assert b["errors"] == 0
        return [k] + [total(f) for f in ("training", "work", "planning", "maintenance",
                     "bytes", "communication", "validation", "delegated", "imports", "refusals")]
    table("Arm Training Work Plan Maintenance Bytes Transport Validation Delegations Imports Refusals".split(),
          [stats(k) for k in rows[0]])
    labels = {
        6: "Complement Redundant Rapid Unreliable Shift",
        7: "2-aligned 2-specialised 2-volatile 4-aligned 4-specialised 4-volatile",
        8: "2-stable-low 2-stable-high 2-shift-low 2-shift-high 6-stable-low 6-stable-high 6-shift-low 6-shift-high"
    }
    if stage in labels:
        print("Mean loss by condition. M3.6.8 averages both schedules.\n")
        step = 2 if stage == 8 else 1
        table(["Arm"] + labels[stage].split(),
              [[k] + [mean(c["loss"] for r in rows for c in r[k]["cells"][j:j+step])
                      for j in range(0, len(rows[0][k]["cells"]), step)] for k in rows[0]])
        print("Midpoint means across all conditions. Unique owners hold at least one unreplicated key.\n")
        table(["Arm", "Distinct", "Duplicates", "Unique owners"],
              [[k] + [mean(c["mid"][j] for r in rows for c in r[k]["cells"]) for j in range(3)]
               for k in rows[0]])
    if stage == 9:
        for metric in ("loss", "coverage"):
            print("Phase", metric, "in protocol order. Coverage counts distinct keys.\n")
            table(["Arm"] + list(map(str, range(1, 13))),
                  [[k] + [mean(p[0] if metric == "loss" else p[1][0]
                               for p in [r[k]["cells"][0]["phases"][j] for r in rows])
                          for j in range(12)] for k in rows[0]])
    if stage == 10:
        print("Retained counts keys immediately after final replacement. Later snapshots precede jobs 256 and 383. Links count matching nonempty routing hints, lineage counts surviving original keys, coverage includes rebuilt keys.\n")
        table(["Arm", "Retained"] + [f"{x} {t}" for t in (256, 383) for x in ("Links","Lineage","Coverage")],
              [[k, mean(r[k]["cells"][0]["retained"] for r in rows)] +
               [mean(r[k]["cells"][0]["continuity"][j][h] for r in rows)
                for j in (2, 3) for h in (1, 2, 3)] for k in rows[0]])


def render(i, stage):
    home = BASE / stage
    run = (home / "latest").read_text()
    report = json.loads((home / run / "report.json").read_bytes())
    data = report["data"]
    assert [d["seed"] for d in data] == list(range(37001+100*i, 37006+100*i))
    rows = [d["rows"] for d in data]
    passed, failed, metrics = evaluate(stage, data)
    verdict = "reject" if failed else "accept" if passed else "inconclusive"
    assert report["metrics"] == metrics and verdict == report["verdict"]
    print(f"## {stage.upper()} | {verdict}\n")
    print(f"[Protocol]({stage}-protocol.md) and [review]({stage}-review.md). Run {run}, "
          f"seeds {data[0]['seed']} through {data[-1]['seed']}. "
          f"Median measured trajectory {median(d['ns'] for d in data)/1000:.1f} us.\n")
    for k, v in metrics.items():
        if k == "mean_loss":
            continue
        if isinstance(v, dict):
            print(f"Paired savings against {k} in ticks {v['savings']}, mean {v['mean']}, "
                  f"excess errors summed {v['excess_errors']}.\n")
        else:
            print(f"{k.capitalize()} {v}\n")
    def averages(fields):
        table(["Arm"]+fields, [[k]+[mean(r[k][f] for r in rows) for f in fields] for k in rows[0]])
    table(["Arm", "Mean loss", "Min", "Max"], [[k, mean(v), min(v), max(v)]
          for k in rows[0] for v in [[r[k]["loss"] for r in rows]]])
    if i == 0:
        table("Arm Ops Nodes Bounded Tight Familiar Shifted ns".split(),
              [[k] + [mean(r[k][f] for r in rows) for f in ("ops","nodes","bounded","tight")] +
               [mean(r[k]["costs"][j] for r in rows) for j in (0,1)] +
               [mean(r[k]["ns"] for r in rows)] for k in rows[0]])
    if i == 1:
        averages("checks trace visits moves build errors missed".split())
        table(["Arm", "Censored delays"], [[k,r["delay"]] for k,r in rows[0].items()])
    if i == 2:
        print("Cells give loss, builds and fast executions. Identical across seeds.\n")
        table(["Arm","2","16","128"], [[k]+r["cells"] for k,r in rows[0].items()])
    if i == 3:
        averages(["errors","located","forecast_misses"])
    if i == 4:
        table(["Pair","0","4","32","256","Return"],
              [[a+" vs "+b]+[mean(difference(r,a,b,h) for r in rows) for h in range(5)]
               for a,b in [("ab","duplicate"),("ab","ba"),("ab","mixed"),("ab","aa"),
                           ("wide","wide_reverse"),("lru","lru_reverse")]])
    if i == 5:
        table("Environment Loss Bytes Validation Construction Hits Refused Unused".split(),
              [[c["env"]]+[mean(r["import"]["cells"][j][f] for r in rows)
                for f in ("loss","bytes","validation","build","hits","refused","unused")]
               for j,c in enumerate(rows[0]["import"]["cells"])])
    if 6 <= i <= 10:
        population(rows, i)


if __name__ == "__main__":
    for index, name in enumerate(DEVELOPMENT):
        render(index, name)
