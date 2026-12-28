"""Separate ledger. Rebuild physical evidence and check causal symmetry."""

import sys, json
from collections import Counter
from m314_store import ROOT, digest, encode, read
from i_consumer import view

PIN = "f0a2b6b9b23cae440e5bbe20aa869e4d338d56c01c573e4824b5ed882880954b"
home = ROOT / "target/o1"


def signature(d):
    return [
        d["before"],
        d["action"],
        d["confidence"],
        d["compatible"],
        [[q["test"], q["value"], q["predicted_gains"]] for q in d["tests"]],
    ]


def audit(n):
    files = set()
    ledger = Counter()
    for j in range(32):
        block = read(home / f"env-{n}-{j}.bin", PIN)
        assert block["seed"] == 430000 + 100 * j
        for domain in ("art", "measure"):
            x = block[domain]
            assert x["development"]["stable"] == x["development"]["restore"]
            for arm, a in x["arms"].items():
                records = a["data"]
                for i in (0, 9):
                    for u, v in [(0, 4), (7, 8)]:
                        left, right = records[i + u], records[i + v]
                        assert left["t"] == right["t"] and signature(
                            left["decision"]
                        ) == signature(right["decision"])
                        ledger["identical_pairs"] += 1
                for row in records:
                    t, d = row["t"], row["decision"]
                    assert d["goal"] == digest(encode(t)) and row["stamp"] == digest(
                        encode(d)
                    )
                    if arm in ("random", "single"):
                        assert len(d["tests"]) == 1
                    if arm == "active" and row["label"] in ("offset", "gain", "both"):
                        states = d["compatible"]
                        assert len(states) == (1 if t["kind"] == "absolute" else 3)
                        ledger["goal_sufficient"] += int(row["result"]["ok"])
                        ledger["unique"] += int(len(states) == 1)
                    if arm == "active" and row["label"] == "hidden":
                        assert not row["result"]["ok"]
                    if arm == "blank":
                        alt = x["arms"]["passive"]["data"][records.index(row)]
                        assert alt["result"] == row["result"]
            for r, control in zip(
                x["control"], x["arms"]["active"]["data"], strict=True
            ):
                assert signature(r["decision"]) == signature(control["decision"])
                assert r["result"]["ok"] == control["result"]["ok"]
                f = r["result"].get("file")
                if not f:
                    continue
                p = home / f
                assert p.resolve().parent == home and p not in files
                files.add(p)
                b = p.read_bytes()
                assert digest(b) == control["result"]["sha"] == r["result"]["sha"]
                t = r["t"]
                shifted = r["label"] in ("both", "hidden")
                offset = (
                    6
                    if r["label"] == "hidden"
                    else (
                        next(
                            q["value"]
                            for q in r["decision"]["tests"]
                            if q["test"] == "zero"
                        )
                        if shifted
                        else 0
                    )
                )
                if domain == "measure":
                    result = json.loads(b)
                    ok = (
                        result["unit"] == t["unit"]
                        and abs(
                            result["value"] * (1 + int(shifted)) + offset - t["raw"][0]
                        )
                        <= 0.01
                    )
                else:
                    rgb = view(b, "native")
                    centre = rgb[128, 128 - offset].astype(float)
                    ok = centre[2 if shifted else 0] - centre[0 if shifted else 2] > 90
                assert ok == r["result"]["ok"]
    assert len(files) == 192
    print(len(files), dict(ledger))


if __name__ == "__main__":
    audit(int(sys.argv[1]))
