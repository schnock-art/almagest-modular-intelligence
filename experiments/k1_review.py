"""Pair-level estimates. Preserve both tasks and cluster all arms by encoder pair."""

from k1_trial import DOMAINS, pin, path, read, np
from statistics import median, mean


def load(n):
    key = pin()
    return {
        d: [read(path(n, d, i), key + str(1200000 + 10000 * j + i)) for i in range(64)]
        for j, d in enumerate(DOMAINS)
    }


def economic(rows):
    usable = []
    for r in rows:
        a, b = [r["scores"][k][0] for k in ("k64", "native")]
        if r["state"] == "accepted" and min(a, b) >= 0.85 and a >= b - 0.05:
            usable.append(r)

    def crossover(r, setup):
        c = r["costs"]
        delta = c[setup] - c["setup_native"]
        running = c["anchor"] - c["native"]
        if delta + running < 0:
            return 1
        return int(delta // (-running) + 1) if running < 0 else None

    return dict(
        n=len(rows),
        eligible=len(usable),
        ns={k: median(r["costs"][k] for r in rows) for k in rows[0]["costs"]},
        ratio=median(r["costs"]["anchor"] / r["costs"]["native"] for r in rows),
        crossings={
            s: [crossover(r, s) for r in usable] for s in ("setup_anchor", "ready")
        },
        faster_recurring=sum(
            r["costs"]["anchor"] < r["costs"]["native"] for r in usable
        ),
    )


def summary(rows):
    def avg(f):
        return float(np.mean([f(r) for r in rows]))

    def both(f):
        return np.mean([f(r) for r in rows], axis=0).tolist()

    scores = {k: both(lambda r: r["scores"][k]) for k in rows[0]["scores"]}
    controls = {}
    for key in rows[0]["controls"]:
        trials = [r["controls"][key] for r in rows]
        a = [x for x in trials if x["accept"]]
        controls[key] = dict(
            accepted=len(a),
            below=sum(x["final"][0] < 0.85 for x in a),
            missed=sum(not x["accept"] and x["final"][0] >= 0.85 for x in trials),
            prefix=[sum(x["validation"][i] >= 0.85 for x in trials) for i in range(4)],
            conditional=mean(x["final"][0] for x in a) if a else None,
            final=np.mean([x["final"] for x in trials], axis=0).tolist(),
        )
    active = {}
    for name in rows[0]["requests"]:
        logs = [r["requests"][name] for r in rows]
        all_scores = np.array([[x["final"] for x in log["records"]] for log in logs])
        proxy = np.array([[x["proxy"] for x in log["records"][:-1]] for log in logs])
        delta = np.diff(all_scores[:, :, 0], axis=1)
        active[name] = dict(
            curve=all_scores.mean(0).tolist(),
            stopped=np.mean(
                [r["records"][r["stop"] - 8]["final"] for r in logs], axis=0
            ).tolist(),
            k=mean(x["stop"] for x in logs),
            stops=[sum(x["stop"] == k for x in logs) for k in [8, 12, 16]],
            proxy_r=float(np.corrcoef(proxy.ravel(), delta.ravel())[0, 1]),
        )
    sizes = {
        k: dict(
            native=both(lambda r: r["sizes"][k]["native"]),
            transfer=both(lambda r: r["sizes"][k]["transfer"]),
            weak=sum(r["sizes"][k]["screen"] < 0.85 for r in rows),
        )
        for k in rows[0]["sizes"]
    }
    return dict(
        n=len(rows),
        scores=scores,
        controls=controls,
        sizes=sizes,
        active=active,
        alignment=avg(lambda r: r["alignment"]),
        rank=avg(lambda r: r["rank"]),
        median_condition=median(r["condition"] for r in rows),
        agreement={
            k: np.mean([r["agreement"][k] for r in rows], axis=0).tolist()
            for k in rows[0]["agreement"]
        },
        shift_below=sum(
            r["state"] == "accepted" and r["scores"]["shift"][0] < 0.85 for r in rows
        ),
        oracle=avg(
            lambda r: max(
                r["scores"][k][0]
                for k in ("raw", "linear", "ridge", "orthogonal", "k64")
            )
        ),
    )


def review(n):
    data = load(n)
    groups = {k: [x for x in v if x["eligible"]] for k, v in data.items()}
    excluded = [r for rows in data.values() for r in rows if not r["eligible"]]
    rows = sum(groups.values(), [])
    rng = np.random.default_rng(1300000)
    idx = [rng.integers(len(g), size=(10000, len(g))) for g in groups.values()]

    def interval(f):
        v = [np.array(list(map(f, g))) for g in groups.values()]
        boot = np.concatenate([a[i] for a, i in zip(v, idx)], axis=1).mean(1)
        return [np.concatenate(v).mean(), *np.quantile(boot, [0.00625, 0.99375])]

    def diff(a, b):
        return interval(lambda x: x["scores"][a][0] - x["scores"][b][0])

    return dict(
        key=pin(),
        excluded=excluded,
        F01=[
            round(sum(r["agreement"]["rotation"][0] * 256 for r in rows)),
            256 * len(rows),
        ],
        F02=diff("k64", "raw"),
        F03=diff("k64", "native"),
        F04={
            d: interval(lambda x: x["sizes"][d]["transfer"][0] - x["scores"]["k64"][0])
            for d in ("8", "32", "64")
        },
        F05=diff("k64", "k8"),
        F06=diff("k128", "k64"),
        F07=diff("far8", "k8"),
        F08=interval(
            lambda x: x["scores"]["k64"][0] - x["controls"]["shuffle"]["final"][0]
        ),
        F09=diff("linear", "k64"),
        F10=[
            sum(
                r["controls"][k]["accept"] for r in rows for k in ("erased", "inverted")
            ),
            2 * len(rows),
        ],
        economics=economic(groups["layout"]),
        pooled=summary(rows),
        domains={d: summary(g) for d, g in groups.items()},
    )
