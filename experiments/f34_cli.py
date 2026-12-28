import json, re
import numpy as np
from f34_trial import records


def review(n):
    key, rs = records(n)
    s = np.random.default_rng(5200000)

    def interval(rows, fn):
        k = len(rows) // 4
        ix = np.hstack([i * k + s.integers(k, size=(10000, k)) for i in range(4)])
        return [
            fn(np.arange(len(rows))),
            *np.quantile(fn(ix), [0.00625, 0.99375]).tolist(),
        ]

    def ci(v):
        a = np.array(v, dtype=float)
        return interval(a, lambda ii: a[ii].mean(axis=-1))

    def totals(rows, k):
        return np.sum([r[k] for r in rows], axis=0).tolist()

    def agg(rows):
        return dict(
            n=len(rows),
            semantic=totals(rows, "fidelity"),
            old=totals(rows, "legacy"),
            mixed=totals(rows, "mixed"),
            typed=totals(rows, "typed"),
            end=totals(rows, "end"),
            edit=totals(rows, "edit"),
            repair=totals(rows, "repair"),
            lost=totals(rows, "lost"),
        )

    amb = [r["amb"] for r in rs]
    t = np.array(
        [
            [[r["costs"][k][j] for j in (0, 1, 3)] for k in ("analytical", "preview")]
            for r in rs
        ]
    )

    def ratio(ii):
        v = t[ii].sum(axis=-3)
        return 1 - v[..., 0, 0] * v[..., 1, 2] / (
            v[..., 1, 0] * np.maximum(1, v[..., 0, 2])
        )

    return dict(
        key=key,
        all=agg(rs),
        families=[agg(rs[i : i + 12]) for i in range(0, 48, 12)],
        ambiguity=[
            {k: sum(r[k] for r in amb if r["overlap"] == v) for k in amb[0]}
            for v in (True, False)
        ],
        hard={
            k: np.sum([r["hard"][k] for r in rs], axis=0).tolist()
            for k in rs[0]["hard"]
        },
        faults={
            f: totals([r for r in rs if r["fault"] == f], "repair")
            for f in ("shift", "swap", "occlude")
        },
        costs=t.sum(axis=0).tolist(),
        F05=ci([r["shared"] and not r["asked"] for r in amb if r["overlap"]]),
        F09=ci(
            [(r["hard"]["aware"][-1][0] - r["hard"]["free"][-1][0]) / 64 for r in rs]
        ),
        F11=ci([int(r["repair"][1]) - int(r["repair"][0]) for r in rs]),
        F12=interval(rs, ratio),
    )


def main(command, args):
    if not __debug__:
        raise SystemExit("assertions required")
    op = args[0] if args else "trace"
    if op in ("run", "review"):
        if len(args) > 2 or (
            len(args) == 2 and not re.fullmatch("[1-9][0-9]{0,4}", args[1])
        ):
            raise SystemExit("positive run number")
        n = int(args[1]) if len(args) == 2 else 1
        result = review(n) if op == "review" else dict(key=records(n, True)[0])
    else:
        from f34_demo import demo

        result = demo(command, op, args[1:])
    print(json.dumps(result, allow_nan=False))
