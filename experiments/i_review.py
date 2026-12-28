"""Reopen physical outputs, replay pool judgments and aggregate by brief."""

import json, statistics as st
from collections import Counter
from i_study import (
    HOME,
    read,
    key,
    guard,
    FAULTS,
    FAMILIES,
    POLICIES,
    judge,
    build,
    svg,
    digest,
    encode,
    raster,
    sense,
)


def require(x):
    if not x:
        raise ValueError("inconsistent study record")


def totals(rows):
    ms = [r["meter"] for r in rows]
    wall = sorted(m["ns"] / 1e6 for m in ms)
    costs = Counter()
    for r in rows:
        for t in r["row"].get("items", [r["row"]]):
            costs.update(t.get("cost", {}))
    return dict(
        ms=sum(wall),
        median=st.median(wall),
        p95=wall[int(0.95 * (len(wall) - 1))],
        cpu=sum(m["cpu"] for m in ms),
        peak=max(m["peak"] for m in ms),
        joules=sum(m["pkg"] for m in ms) if all(m["pkg"] for m in ms) else None,
        stages_ms={k: v / 1e6 for k, v in costs.items()},
    )


def review(n):
    guard()
    token = key()
    ds = [read(HOME / f"i-run-{n}-{i}.bin", token) for i in range(24)]
    files = set()

    def get(file, sha):
        path = HOME / file
        require(path.resolve().parent == HOME and file not in files)
        files.add(file)
        b = path.read_bytes()
        require(digest(b) == sha)
        return b

    def hit(d, p, k=8, mode="native"):
        s = d["shadow"]["row"]
        vs = s["outcomes"][mode][:k]
        return (
            any(v["valid"] for v in vs)
            if p == "oracle"
            else vs[s["choices"][str(k)][p]]["valid"]
        )

    for d in ds:
        g = d["goal"]
        sh = d["shadow"]["row"]
        require(digest(encode([sh["predictions"], sh["choices"]])) == sh["stamp"])
        for i, p in enumerate(sh["predictions"]):
            b = svg(build(g, p["candidate"]))
            require(
                digest(b) == p["sha"]
                and p["root"] == g["id"]
                and p["state"] == "hypothetical"
            )
            for mode, vs in sh["outcomes"].items():
                require(judge(g, b, mode) == vs[i])
        for r, t in zip(
            d["memory"]["row"]["records"], d["disk"]["row"]["records"], strict=True
        ):
            require(r[:4] == t[:4])
            for entry in (r, t):
                if entry[-1]:
                    b = get(entry[-1], entry[0])
                    rgb = raster(b)
                    require(
                        digest(rgb.tobytes()) == entry[1]
                        and sense(rgb) == entry[2]
                        and judge(g, b) == entry[3]
                    )
        for p in ("first", "combined", "selective"):
            r = d[p]["row"]
            require(
                r["index"] == sh["choices"]["8"][p]
                and r["sha"] == sh["predictions"][r["index"]]["sha"]
            )
            require(
                judge(g, get(r["file"], r["sha"])) == r["verdict"]
                and r["verdict"]["valid"] == hit(d, p)
            )
        for p, a in d["controls"].items():
            for tr in a["row"]["items"]:
                for step in tr["steps"]:
                    b = get(step["file"], step["sha"])
                    require(
                        judge(g, b, "mono" if tr["fault"] == "mono" else "native")
                        == step["judge"]
                    )
                if p == "fresh" and tr["fault"] != "transient":
                    require(tr["steps"][0]["sha"] == tr["steps"][-1]["sha"])

    def selection(group):
        return {p: sum(hit(d, p) for d in group) for p in POLICIES + ["oracle"]}

    def group(rows):
        reuse = {k: sum(d["reuse"][k] for d in rows) for k in rows[0]["reuse"]}
        return dict(
            selection=selection(rows),
            reuse=reuse,
            disk_ms=totals([d["disk"] for d in rows])["ms"],
            memory_ms=totals([d["memory"] for d in rows])["ms"],
        )

    def mismatch(mode):
        pairs = [
            (p["valid"], v["valid"])
            for d in ds
            for p, v in zip(
                d["shadow"]["row"]["predictions"], d["shadow"]["row"]["outcomes"][mode]
            )
        ]
        return dict(
            confusion=Counter(str(int(p)) + str(int(v)) for p, v in pairs),
            selected=sum(hit(d, "combined", 8, mode) for d in ds),
            oracle=sum(hit(d, "oracle", 8, mode) for d in ds),
        )

    def control(p):
        rows = [d["controls"][p] for d in ds]
        cases = [x for a in rows for x in a["row"]["items"]]
        out = {}
        for f in FAULTS:
            steps = [x["steps"] for x in cases if x["fault"] == f]
            out[f] = dict(
                initial=sum(t[0]["judge"]["valid"] for t in steps),
                final=sum(t[-1]["judge"]["valid"] for t in steps),
                attempts=sum(map(len, steps)),
                broken=sum(
                    a and not b
                    for t in steps
                    for a, b in zip(t[0]["judge"]["checks"], t[-1]["judge"]["checks"])
                ),
                repeated=sum(len(t) > 1 and t[0]["sha"] == t[-1]["sha"] for t in steps),
                work_ms=sum(x["cost"]["work"] for x in cases if x["fault"] == f) / 1e6,
            )
        return dict(totals=totals(rows), by_fault=out)

    out = dict(
        token=token,
        files=len(files),
        warm_peak=ds[0]["warm_peak"],
        all=group(ds),
        families={
            f: group([d for d in ds if d["goal"]["kind"] == f]) for f in FAMILIES
        },
        costs={
            p: totals([d[p] for d in ds])
            for p in ("disk", "memory", "shadow", "first", "combined", "selective")
        },
        controls={p: control(p) for p in ds[0]["controls"]},
        transfer={mode: mismatch(mode) for mode in ds[0]["shadow"]["row"]["outcomes"]},
        nested={k: sum(hit(d, "combined", k) for d in ds) for k in (1, 2, 4, 8)},
        operations={
            p: dict(
                simulations=sum(d[p]["row"]["simulations"] for d in ds),
                discarded_ms=sum(d[p]["row"]["discarded"] for d in ds) / 1e6,
                clean_ms=sum(d[p]["meter"]["ns"] for d in ds if hit(d, "first")) / 1e6,
            )
            for p in ("first", "combined", "selective")
        },
    )
    print(json.dumps(out, indent=2))
