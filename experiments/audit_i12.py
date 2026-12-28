"""Independent accounting and consumer sensitivity. No studio or study imports."""

import json, sys
from collections import Counter
from xml.etree import ElementTree as ET
from m314_store import ROOT, read, encode, digest

sys.path.insert(0, str(ROOT / "target/o1-lib"))
import cv2, numpy as np, resvg_py

home = ROOT / "target/o1"
pin = "14d89d416d89a160d837989121e79eb74991f62534e097f2fe499b11bca45644"
counts = Counter()
false = []
summaries = {}
damage = Counter()
for i in range(24):
    d = read(home / f"i-run-{int(sys.argv[1])}-{i}.bin", pin)
    g = d["goal"]
    f = g["kind"]
    s = d["shadow"]["row"]
    assert (
        len(s["predictions"]) == 8 and len({p["root"] for p in s["predictions"]}) == 1
    )
    assert g["id"] == digest(encode([f, g["n"], g["seed"]]))
    vs = s["outcomes"]["native"]
    for p, v in zip(s["predictions"], vs):
        if p["valid"] != v["valid"]:
            false.append([f, g["n"], p["candidate"]["radius"], v["checks"]])
    candidates = [p["candidate"] for p in s["predictions"]]
    analytic = next(
        (
            j
            for j, c in enumerate(candidates)
            if c["front"]
            and c["ink"] in ("#efa929", "#d32748")
            and c["radius"] >= g["min_radius"]
        ),
        0,
    )
    counts["analytical"] += vs[analytic]["valid"]
    counts["memory final"] += d["memory"]["row"]["records"][-1][3]["valid"]
    for k in ("first", "combined", "selective"):
        r = d[k]["row"]
        b = (home / r["file"]).read_bytes()
        assert digest(b) == r["sha"] == s["predictions"][r["index"]]["sha"]
        tree = ET.fromstring(b)
        assert all(
            e.tag.split("}")[-1] in ("svg", "circle", "rect", "polygon")
            for e in tree.iter()
        )
        circles = [e for e in tree if e.tag.endswith("}circle")]
        assert len(circles) == g["count"]
        img = cv2.imdecode(
            np.frombuffer(resvg_py.svg_to_bytes(svg_string=b.decode()), np.uint8), 1
        )
        mask = img[:, :, 2].astype(float) - img[:, :, 0] > 60
        ok = all(
            float(e.get("r")) >= g["min_radius"]
            and mask[int(float(e.get("cy"))), int(float(e.get("cx")))]
            for e in circles
        )
        counts[k + " centre"] += ok
        counts[k + " verified"] += r["verdict"]["valid"]
        counts[k + " disagreement"] += ok != r["verdict"]["valid"]
    if f == "gasket":
        a = summaries.setdefault(g["n"], Counter())
        a["count"] += 1
        a["marks"] += s["predictions"][0]["marks"]
        a["simulation_ns"] += sum(p["ns"] for p in s["predictions"])
        a.update(d["reuse"])
    for p, block in d["controls"].items():
        for case in block["row"]["items"]:
            if case["fault"] == "transient":
                counts[p + " transient ns"] += sum(
                    t for k, t in case["cost"].items() if k != "audit"
                )
            if case["fault"] in ("shift", "layer"):
                counts[p + " persistent ns"] += sum(
                    t for k, t in case["cost"].items() if k != "audit"
                )
            if case["fault"] == "clean":
                assert case["steps"][-1]["judge"]["valid"]
            counts["audit ns"] += case["cost"]["audit"]
print(json.dumps(dict(counts=counts, false=false, depth=summaries)))
