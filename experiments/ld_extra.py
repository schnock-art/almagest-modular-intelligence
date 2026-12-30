# SPDX-License-Identifier: MPL-2.0
"""Descriptive post-registration controls. No inference."""

import json, tracemalloc
from random import Random
from collections import Counter
from ld_infer import session, paired, decode, panel
from ld_review import oracle, LOCK
from ld_port import deterministic, evidence, execute, record, validate, NUMERIC, LABELS
from ld_host import Host, regression


def supplement(n):
    out = {}
    rows = paired()
    cpu = session(n, "cpu")
    for name in ("small", "large"):
        bank = session(n, name)
        c = Counter()
        for r in rows:
            f, i, y = r["f"], r["id"], r["y"]
            width = len(LABELS[f])

            def get(route, b=bank):
                return decode(b[i, route], f, route)

            codes = set(get("four")) - {None}
            c[f"null{width}"] += len(codes) / width
            c[f"hit{width}"] += y in codes
            a = get("single")[0]
            d = deterministic(f, r["text"], LOCK["det"])
            c["union"] += y in codes | {d}
            c["hybrid_pair"] += y in (a, d)
            e = evidence(f, 50000 + i)
            alt = evidence(f, 60000 + i)
            if r["probe"]:
                c["probe_hit"] += a == y
                if name == "small":
                    for t in ("single", "direct"):
                        c[t + "_same"] += get(t, cpu) == get(t)
                if f in NUMERIC:
                    c["changed_numeric"] += alt != e
                    c["direct_pair"] += all(
                        get(t)[0] == oracle(f, y, v)
                        for t, v in [("direct", e), ("changed", alt)]
                    )
            c["typed_pair"] += all(
                execute(f, a, v) == oracle(f, y, v) for v in [e, alt]
            )
            if f == "control":
                c["miss" if y < 4 else "over"] += (a is not None and a < 4) != (y < 4)
        out[name] = c
    c = Counter()
    for r in panel():
        if r["f"] != "control":
            continue
        y = r["y"]
        a = deterministic("control", r["text"], LOCK["withdrawal"])
        h = Host()
        h.stop(a)
        if y < 4:
            op = ["question", "drawing", "reuse", "question"][y]
            c["exact"] += a == y
            c["exposed"] += h.can(op)
            h.stop(y)
            assert not h.can(op)
            for scope in list(h.blocks):
                assert h.renew(scope, h._renewal)
            c["renewed"] += h.can(op)
    out["host"] = dict(**c, **regression())
    return out


def bench():
    from a43_cost import Package, measure

    rows = []
    for r in paired():
        f, t = r["f"], r["text"]
        e = evidence(f, r["id"] + 50000)
        rows.append(
            (
                f,
                t,
                e,
                deterministic(f, t),
                oracle(f, r["y"], e),
                evidence(f, 60000 + r["id"]),
            )
        )
    jobs = dict(
        read=lambda f, t, e, a, y, v: deterministic(f, t),
        graph=lambda f, t, e, a, y, v: record(f, t, e, [a], a, "scope"),
        validate=lambda f, t, e, a, y, v: validate(f, t, a),
        execute=lambda f, t, e, a, y, v: execute(f, a, e),
        counterfactual=lambda f, t, e, a, y, v: execute(f, a, v),
        checked=lambda f, t, e, a, y, v: execute(f, deterministic(f, t), e) == y,
    )
    p = Package()
    out = {}
    try:
        for j in range(3):
            for k in Random(751 + j).sample(list(jobs), len(jobs)):
                fn = jobs[k]

                def batch():
                    return [fn(*r) for r in rows]

                if j == 0:
                    tracemalloc.start()
                    b = batch()
                    out[k] = dict(peak=tracemalloc.get_traced_memory()[1], windows=[])
                    tracemalloc.stop()
                    if k == "checked":
                        assert sum(b) == 211
                _, stats = measure(p, lambda: sum(len(batch()) for _ in range(150)))
                out[k]["windows"].append(stats)
    finally:
        p.close()
    return out


if __name__ == "__main__":
    print(json.dumps(dict(results=supplement("1"), batch60000=bench()), indent=2))
