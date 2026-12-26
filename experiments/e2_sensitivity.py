"""Post-registration sensitivity checks. No changes to E2 decision rules."""
import json
import sys
from pathlib import Path
from statistics import median

from e2_review import ARMS, HIST, interval, output, pct, verify


def sensitivity(blocks):
    output("arm", "saving_vs_batch", "low", "high", "energy_pct_vs_batch",
           "energy_low", "energy_high", "scalar_pct", "m1_pct", "mixed_pct",
           "change_pct", "scalar_p90_repeat_target", "scalar_p90_paired_target")
    for a in ARMS:
        savings = [-pct(b[a]["wall"], b["batch"]["wall"]) for b in blocks]
        energy = [pct(b[a]["hi"]-b[a]["lo"], b["batch"]["hi"]-b["batch"]["lo"])
                  for b in blocks]
        histories = []
        for i in range(len(HIST)):
            histories.append(median(pct(sum(t[i] for t in b[a]["times"]),
                                        sum(t[i] for t in b["off"]["times"])) for b in blocks))
        repeat, paired = [], []
        for i in range(1, 4):
            ref = median(b["repeat"]["rows"][i]["wall"] for b in blocks)
            for b in blocks:
                forecast = b[a]["rows"][i]["forecast"]
                if forecast:
                    ns = 8192*forecast["ns"]
                    repeat.append(abs(pct(ns, ref)))
                    paired.append(abs(pct(ns, b["off"]["rows"][i]["wall"])))
        output(a, *interval(savings), *interval(energy), *histories,
               *(sorted(values)[43] if values else None for values in (repeat, paired)))


if __name__ == "__main__":
    data = json.loads(Path(sys.argv[1]).read_bytes())["blocks"]
    verify(data)
    sensitivity(data)
