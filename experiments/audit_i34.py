"""Independent accounting, calibration reconstruction and on-disk verification."""

from collections import Counter
from xml.etree import ElementTree as ET
import json, sys
from m314_store import ROOT, read, digest
from j_observer import observe

home = ROOT / "target/o1"
pin = "db301fbea452abe8b7cfe6a8f066a65174dfefd4e34217228dfe7a3a73128669"


def audit(n):
    files = set()

    def verify(g, result):
        name = result["file"]
        assert name not in files and (home / name).resolve().parent == home
        files.add(name)
        b = (home / name).read_bytes()
        assert digest(b) == result["sha"]
        root = ET.fromstring(b)
        assert len(root) <= 64 and all(
            e.tag.split("}")[-1] in ("svg", "rect", "polygon", "polyline", "circle")
            for e in root.iter()
        )
        assert observe(g, b) == result["observation"]
        return result["observation"]["valid"]

    def features(p):
        return tuple(bool(p[k]) for k in ["valid", "small", "exposed", "wide", "safe"])

    counts = Counter()
    hits = Counter()
    roots = set()
    cp = read(home / f"j-{n}-cal.bin", pin)
    for item in cp["cal"]["data"]:
        g = item["goal"]
        assert g["id"] not in roots
        roots.add(g["id"])
        assert item["prediction"]["sha"] == item["result"]["sha"]
        y = verify(g, item["result"])
        for k in (1, 2, 5):
            f = features(item["prediction"])[:k]
            counts[f] += 1
            hits[f] += y
    assert len(roots) == 160

    def confidence(p):
        q = 0.95 if p["valid"] else 0.05
        for k in (1, 2, 5):
            f = features(p)[:k]
            q = (5 * q + hits[f]) / (5 + counts[f])
        return q

    stats = Counter()
    for j in range(32):
        block = read(home / f"j-{n}-{j}.bin", pin)
        extra = read(home / f"j-margin1-{j}.bin", pin) if n == 1 else None
        rows = block["rows"]["data"]
        for i, r in enumerate(rows):
            g = r["goal"]
            assert g["id"] not in roots
            roots.add(g["id"])
            a = r["forecast"]
            ps = a["predictions"]
            assert all(p["hypothetical"] and p["root"] == g["id"] for p in ps)
            qs = list(map(confidence, ps[:8]))
            assert qs[0] == a["scores"]["broad"]
            first = next((i + 1 for i, q in enumerate(qs) if q >= 0.8), 8)
            assert a["history"]["broad"][0] == first
            full = max(range(8), key=lambda k: (qs[k], ps[k]["observables"]["area"]))
            stats["fixed_calibrated"] += r["outcomes"][full]["valid"]
            stats["all_valid_candidates"] += sum(o["valid"] for o in r["outcomes"])
            stats["geometry_valid"] += sum(all(o["checks"][:3]) for o in r["outcomes"])
            stats["distinct_proposals"] += len({p["sha"] for p in ps})
            stats["no_oracle16"] += not any(o["valid"] for o in r["outcomes"])
            if extra:
                res = extra["data"][i]
                assert res["sha"] == ps[a["choices"]["margin"]]["sha"]
                stats["margin"] += verify(g, res)
        for label, arms in block["ops"].items():
            gs = [
                r["goal"]
                for r in rows
                if (r["goal"]["design"] == "plain") == (label == "familiar")
            ]
            for method, arm in arms.items():
                for g, item in zip(gs, arm["data"], strict=True):
                    stats[method] += verify(g, item["result"])
    assert len(roots) == 544
    print(json.dumps(dict(files=len(files), stats=stats), indent=2))


if __name__ == "__main__":
    audit(int(sys.argv[1]))
