"""Independent finite ledger and visible component audit. No imports from O1."""

import csv
import io
import json
import sys
from collections import Counter
from xml.etree import ElementTree as ET
from m314_store import ROOT, digest, read

sys.path.insert(0, str(ROOT / "target/o1-lib"))
import cv2
import numpy as np
import resvg_py

TOKEN = "5453f45d533269e3996dc775772921067ca638e7e0ebafc4f92ad958055f1f7d"
home = ROOT / "target/o1"
names = set()
counts = Counter()
miss = []


def fetch(name):
    assert name not in names and (home / name).resolve().parent == home
    names.add(name)
    return (home / name).read_bytes()


def reports(row):
    ds = []
    for rec in row["outputs"]:
        name = rec["file"]
        text = fetch(name).decode()
        if name.endswith(".json"):
            d = json.loads(text)
        elif name.endswith(".txt"):
            d = {
                k: json.loads(v)
                for k, v in (line.split(": ", 1) for line in text.splitlines())
            }
        else:
            items = []
            for entry in csv.DictReader(io.StringIO(text)):
                assert all(v.startswith("j:") for v in entry.values())
                item = {k: json.loads(v[2:]) for k, v in entry.items()}
                d = item.pop("metadata")
                items.append(item)
            d["rows"] = items
        ds.append(d)
        counts["reports"] += 1
    assert ds[0] == ds[1] == ds[2]
    d = ds[0]
    assert d["goal"] == row["kind"] and d["provenance"] == [
        "synthetic",
        row["kind"],
        row["k"],
    ]
    assert (
        digest(json.dumps(d["rows"], separators=(",", ":")).encode()) == d["evidence"]
    )
    assert len(set(r["id"] for r in d["rows"])) == len(d["rows"])


def inspect(row):
    starts = {}
    kind, n, r = row["g"]
    for trial in row["trials"]:
        steps = trial["steps"]
        p, f = trial["policy"], trial["fault"]
        assert trial["goal"] == row["g"] and 1 <= len(steps) <= 3
        assert starts.setdefault(f, steps[0]["sha"]) == steps[0]["sha"]
        assert steps[0]["pass"] == (f == "clean")
        counts[p + " first retry"] += steps[min(1, len(steps) - 1)]["pass"]
        if p == "combined" and not steps[-1]["pass"]:
            miss.append((kind, n, f, len(steps), steps[0]["observation"][0]))
        for step in steps:
            b = fetch(step["file"])
            assert digest(b) == step["sha"] and len(b) == step["size"]
            root = ET.fromstring(b)
            assert all(
                el.tag.split("}")[-1] in ("svg", "rect", "circle") for el in root.iter()
            )
            png = resvg_py.svg_to_bytes(svg_string=b.decode(), background="white")
            rgb = cv2.imdecode(np.frombuffer(png, np.uint8), 1)
            mask = cv2.inRange(rgb, (45, 5, 145), (130, 110, 255))
            contours = cv2.findContours(
                mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
            )[0]
            boxes = [cv2.boundingRect(c) for c in contours]
            valid = len(boxes) == n and all(
                min(x, y, 256 - x - w, 256 - y - h) >= 20
                and max(abs(w - 2 * r), abs(h - 2 * r)) <= 2
                for x, y, w, h in boxes
            )
            counts["visible disagreement"] += valid != step["pass"]
            if valid != step["pass"]:
                counts[f"{p}/{f}/contour-{valid}"] += 1
            counts["svg"] += 1
            counts["external success"] += step["pass"]


for i in range(36):
    row = read(home / f"run-{int(sys.argv[1])}-{i}.bin", TOKEN)["row"]
    (reports if "outputs" in row else inspect)(row)
print(dict(counts), miss)
