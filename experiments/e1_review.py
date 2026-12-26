"""Independent E1 record reduction. Standard library only, no worker imports."""
import json
import sys
from statistics import median
from pathlib import Path

COUNTS = dict(zip("scalar 16 1024 65536 pipeline ocr".split(),
                  [200000, 65536, 1024, 32, 8192, 16]))
PROBES = "noop clock counter boundary trace alloc copy validate quota json".split()


def audit(record):
    blocks = record["blocks"]
    if len(blocks) != 24 or record["meta"]["joules"] is not None:
        raise ValueError("record scope")
    data = {}
    for b, rows in enumerate(blocks):
        seen = set()
        for name, arm, phase, n, wall, cpu, events, size, rss in rows:
            key = name, arm
            expected = n if arm == "F" else n // 16 if arm == "S" else 0
            if (key in seen or n != COUNTS.get(name, 65536) or phase != b % 16
                    or events != expected or wall <= 0 or rss <= 0 or size < events
                    or (name in COUNTS and (type(cpu) is not int or cpu < 0))):
                raise ValueError(key)
            seen.add(key)
            data.setdefault(key, []).append((wall / n, (cpu or 0) / n, rss, size / n))
        if seen != ({(k, a) for k in COUNTS for a in "DMRSF"}
                    | {(k, "D") for k in PROBES}):
            raise ValueError("coverage")
    return data


def contrast(a, b):
    delta = [x[0] - y[0] for x, y in zip(a, b)]
    pct = [100 * d / y[0] for d, y in zip(delta, b)]
    ordered = sorted(pct)
    return (median(delta), median(pct), ordered[6], ordered[17],
            median(pct[:12]), median(pct[12:]))


def decision(result, noise):
    if noise[2] > 0 or noise[3] < 0:
        return "uncertain"
    if result[2] > 5:
        return "material"
    return "small" if result[3] < 5 else "uncertain"


def report(data):
    print("task,arm,ns,successes_s,cpu_ns,bytes_task,rss_min,rss_max,"
          "delta_ns,pct,low,high,first_pct,last_pct,gate")
    for name in [*COUNTS, *PROBES]:
        task = name in COUNTS
        if task:
            noise = contrast(data[name, "R"], data[name, "M"])
        for arm in ("DMRSF" if task else "D"):
            rows = data[name, arm]
            ns = median(x[0] for x in rows)
            cpu = sum(x[1] for x in rows) / len(rows)
            ref = (name, "D" if arm in "DM" else "M") if task else ("noop", "D")
            result = contrast(rows, data[ref])
            gate = decision(result, noise) if task and arm in "MSF" else "-"
            rss = [x[2] for x in rows]
            values = [ns, 1e9/ns, cpu, median(x[3] for x in rows),
                      min(rss), max(rss), *result]
            fields = [f"{x:.8g}" for x in values]
            if not task:
                fields[1:3] = ["", ""]
            print(name, arm, *fields, gate, sep=",")


if __name__ == "__main__":
    report(audit(json.loads(Path(sys.argv[1]).read_bytes())))
