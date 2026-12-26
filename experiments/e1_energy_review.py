"""Audit raw E1 package endpoints and longer-window wall sensitivity."""
import json
import sys
from pathlib import Path
from statistics import median

from e1_review import COUNTS


def audit_energy(rows):
    values = {}
    for name, arm, block, n, lo, hi, interval, batch, events in rows:
        key = name, arm, block
        if key in values or not 0 < lo < hi or interval <= 0:
            raise ValueError(key)
        if name == "idle":
            if n or batch or events:
                raise ValueError(key)
            values[key] = None
            continue
        if (n <= 0 or n % 16 or not 0 < batch <= interval
                or events != {"S": n//16, "F": n}.get(arm, 0)):
            raise ValueError(key)
        values[key] = (3600*(hi-lo)/10**12/n, batch/n)
    expected = {(name, a, b) for name in COUNTS for a in "DMRSF" for b in range(8)}
    if set(values) != expected | {("idle", "-", b) for b in range(8)}:
        raise ValueError("missing cells")
    return values


def report(data):
    print("task,arm,J_success,pct_M,min_pct,max_pct,long_ns,long_pct_M")
    for name in COUNTS:
        for a in "DMRSF":
            rows = [data[name, a, b] for b in range(8)]
            energy, wall = zip(*rows)
            e = [100*(x/data[name, "M", b][0]-1) for b, x in enumerate(energy)]
            w = [100*(x/data[name, "M", b][1]-1) for b, x in enumerate(wall)]
            fields = median(energy), median(e), min(e), max(e), median(wall), median(w)
            print(name, a, *(f"{x:.6g}" for x in fields), sep=",")


if __name__ == "__main__":
    report(audit_energy(json.loads(Path(sys.argv[1]).read_bytes())))
