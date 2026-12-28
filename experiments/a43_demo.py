"""Theseus' Garden. Fresh O1 constructions, hidden pixel feedback, immutable histories."""

import json
from math import sin, cos, tau
from time import perf_counter_ns as now
from m314_store import ROOT, digest, encode
from i_study import send
from f12_core import mark, svg, INK, BLUE, WHITE, GOLD, RED, raster, inspect, np, rng
from f12_gallery import paper, curve, disk
from a43_learn import SPACE, bit, Claim, grammar, first, execute, learn, choose, update
from a43_world import world
from a43_trial import transfer, search, start, verified

DEST = ROOT / "docs/a43-gallery"
SEED = 4400000
ORIGINAL = tuple(range(5))
NEW = tuple(range(5, 10))


def garden(x):
    complete, central, wide, sun, star, tilt, vein = [bit(x, i) for i in range(7)]
    bg, light, petal, inside = (
        (INK, GOLD, WHITE, BLUE) if sun else (BLUE, WHITE, GOLD, INK)
    )
    cx = 128 if central else 160
    rad = 68 if wide else 43
    angle = -tau / 4 + tilt * 0.44
    centres = [
        (cx + rad * cos(angle + i * tau / 5), 128 + rad * sin(angle + i * tau / 5))
        for i in range(5)
    ]
    m = paper(bg) + [disk(128, 128, r, "none", light, 1) for r in (115, 119)]
    for i, (u, v) in enumerate(centres):
        a, b = centres[(i + 1 + star) % 5]
        m.append(mark("line", [u, v, a, b], light, light, 2))
        t = angle + i * tau / 5
        m.append(
            mark("polygon", curve(cx, 128, t, rad * 0.86, 6, 9 if vein else -9), light)
        )
    m.extend(
        [
            disk(cx, 128, 16, bg, light, 1),
            disk(cx, 128, 9, light),
            disk(cx, 128, 5, inside),
        ]
    )
    for i, (u, v) in enumerate(centres):
        m.append(disk(u, v, 24, inside, light, 1))
        phase = rng(SEED, "stamen", i).uniform(0, tau)
        for j in range(6):
            t = phase + j * tau / 6
            m.append(
                mark(
                    "polygon",
                    curve(u, v, t, 23, 5, 3 if vein else -3),
                    petal if j % 2 else light,
                )
            )
        m.append(disk(u, v, 8, bg))
        m.append(disk(u, v, 6, RED if complete or i != 2 else WHITE))
    return svg(m)


def observed(x):
    return int(inspect(raster(garden(x)), 5)[0])


def discovery():
    ini = [(x, observed(x)) for x in (127, 71, 0, 56)]
    q = [x for x in SPACE if x not in dict(ini)]
    m = learn(ini)
    codes, forms, _ = grammar()
    history = []
    while m.bit_count() > 1 and len(history) < 32:
        i = first(m)
        x = choose(m, q, 127, "challenge")
        q.remove(x)
        guess = execute(codes[i], x)
        y = observed(x)
        ids = [k for k in range(len(forms)) if bit(m, k)][:3]
        m = update(m, x, y)
        history.append(
            dict(
                proposed=codes[i],
                competition=[codes[j] for j in ids],
                experiment=x,
                changed=127 ^ x,
                expected=guess,
                observed=y,
                remaining=m.bit_count(),
                revision=codes[first(m)] if m else None,
            )
        )
    assert m.bit_count() == 1
    evidence = tuple(ini + [(v["experiment"], v["observed"]) for v in history])
    c = Claim(
        "five visible, central, radial band",
        "seven switches, O1 256px",
        digest(encode(evidence)),
        evidence,
    )
    checks = [x for x in q if observed(x) != c.answer(x, c.goal, c.scope)]
    assert not checks
    return dict(
        seed=SEED,
        initial=ini,
        history=history,
        claim=c.describe(),
        remaining_checked=len(q),
        violations=checks,
    )


def counter(report):
    return next(v for v in report["history"] if v["expected"] != v["observed"])


def stages(report):
    yield "origin", 127, ORIGINAL, True
    yield "pigment", 119, ORIGINAL, True
    yield "turn", 87, ORIGINAL, True
    for k in range(1, 6):
        yield "graft" + str(k), 87 if k < 3 else 71, NEW[:k] + ORIGINAL[k:], True
    yield "replica", 127, NEW, False
    yield "salvage", 127, ORIGINAL, False
    yield "failure", 126, ORIGINAL, False
    yield "other", 7, NEW, False
    yield "challenge", counter(report)["experiment"], NEW, False


def gallery(write=False):
    report = discovery()
    original = raster(garden(127))
    log = {}
    parent = None
    for name, x, ids, continuous in stages(report):
        blob = garden(x)
        path = DEST / (name + ".svg")
        if write:
            _, actual = send(["theseus", name], blob)
            with path.open("xb") as f:
                f.write(actual)
        if path.read_bytes() != blob:
            raise ValueError("changed exhibition")
        rgb = raster(blob)
        passed, obs = inspect(rgb, 5)
        predicted = execute(report["claim"]["proposed"], x)
        assert predicted == passed
        log[name] = dict(
            state=x,
            components=ids,
            originals=len(set(ids) & set(ORIGINAL)),
            parent=parent if continuous else None,
            same_edges=bool(bit(x, 4)),
            same_positions=all(bit(x, i) for i in (1, 2, 5)),
            changed_pixels=float(np.any(original != rgb, axis=2).mean()),
            geometry=obs,
            predicted=predicted,
            observed=passed,
            hash=digest(blob),
        )
        if continuous:
            parent = name
    result = dict(discovery=report, history=log)
    path = DEST / "ledger.json"
    if write:
        with path.open("x") as f:
            json.dump(result, f, indent=2)
            f.write("\n")
    if json.loads(path.read_text()) != json.loads(json.dumps(result)):
        raise ValueError("changed ledger")
    return log


def demo(op):
    if op == "gallery":
        return gallery()
    if op == "transfer":
        s = 4500000
        y, o, _ = world(s, "network", 6)
        ini, q, _, v, _ = start(s, y, o[-1])
        m, _ = search(ini, q, y.__getitem__, "split")
        return [transfer(s + 1, "network", o, verified(m, y, v), l) for l in (6, 3)]
    if op not in (
        "discover",
        "inspect",
        "compare",
        "investigate",
        "counterexample",
        "revise",
        "trace",
    ):
        raise SystemExit("unsupported view")
    t = now()
    r = discovery()
    r["elapsed_ns"] = now() - t
    if op == "trace":
        return r
    if op == "inspect":
        return r["claim"]
    if op == "investigate":
        return r["history"]
    if op == "counterexample":
        return counter(r)
    if op == "revise":
        return [counter(r), r["claim"]]
    if op == "compare":
        return [r["history"][0]["proposed"], r["claim"]["proposed"]]
    return {k: r[k] for k in ("initial", "claim", "remaining_checked", "elapsed_ns")}
