"""Predefined reference requests and paired construction trials."""

from time import perf_counter_ns as wall, process_time_ns as cpu
from dataclasses import replace, asdict
from m314_store import BASE, save, read, exclusive, digest, encode, signature
from f34_art import build, paint, grade, valid, features, observe, accepts, rng, np, cv
from f34_text import Goal, parse, witness
from f34_reference import judge
from i_studio import raster
from language import parse as legacy

B = (1, 2, 4, 8, 16, 32, 64)


def cases(i):
    f, j = divmod(i, 12)
    k = ("flowers", "suns", "tiles", "nodes")[f]
    n = 3 + j % 4
    t = ("warm", "mostly cool", "mostly warm")[j // 4]
    l = "row" if j % 2 else "ring"
    s = "near" if j % 3 else "wide"
    g = Goal(k, n, t, l, s)
    num = ("three", "four", "five", "six")[j % 4]
    end = "near the centre" if s == "near" else "far apart"
    other = "close together" if s == "near" else "widely spaced"
    familiar = f"Draw {num} {t} {k} in a {l} {end}."
    combo = f"Please arrange in a {l}, {n} {t.replace('mostly', 'predominantly')} {k} {other}."
    unseen = f"{num.capitalize()} {t} {k} are to be drawn in a {l}, {end}."
    term = ("melancholic", "nostalgic", "welcoming", "remembering winter")[(j + f) % 4]
    mixed = familiar.replace(k, term + " " + k)
    if j % 2 == 0:
        tone = "cool" if j % 4 == 2 else "warm"
        phrase = f"Draw {num} {tone} or mostly {tone} {k}."
        ref = [Goal(k, n, "mostly " + tone), Goal(k, n, tone)]
    elif j % 4 == 1:
        phrase = f"Draw {num} {k} in a row or a ring."
        ref = [Goal(k, n, layout=u) for u in ("row", "ring")]
    else:
        phrase = f"Draw {num} warm or cool {k}."
        ref = [Goal(k, n, u) for u in ("warm", "cool")]
    return g, (familiar, combo, unseen, mixed), term, phrase, ref


def delivery(g, parts, fault="clean", fix=False):
    if fault == "shift" and fix:
        parts = tuple(replace(p, x=p.x - 24) for p in parts)
    if fault == "swap" and fix:
        parts = tuple(replace(p, warm=not p.warm) for p in parts)
    rgb = raster(paint(g, parts))
    if fault == "shift":
        rgb = cv.warpAffine(
            rgb,
            np.float32([[1, 0, 24], [0, 1, 0]]),
            (256, 256),
            borderValue=(25, 45, 80),
        )
    elif fault == "swap":
        r, h, b = rgb.astype(np.int16).transpose(2, 0, 1)
        rgb[(r - h > 105) & (r - b > 75)] = (36, 75, 192)
        rgb[(b - r > 110) & (b - h > 85)] = (211, 39, 72)
    elif fault == "occlude" and not fix:
        p = parts[0]
        rgb = np.ascontiguousarray(rgb)
        cv.circle(rgb, (int(p.x), int(p.y)), 10, (25, 45, 80), -1)
    elif fault == "lost":
        rgb[:] = (25, 45, 80)
    return rgb


def route(g, seed, visual, k=8, method="aware"):
    entries = []
    for i in range(k):
        ps = build(g, seed, i, method)
        if not valid(g, ps):
            continue
        if visual:
            obs = observe(delivery(g, ps))
            if not accepts(g, obs):
                continue
            f = features([p for p, _ in obs])
        else:
            f = features(ps)
        entries.append((grade(g, f), i, ps))
    if not entries:
        return None, False
    _, i, ps = max(entries, key=lambda v: v[0])
    rgb = delivery(g, ps)
    internal = accepts(g, observe(rgb))
    external = judge(g, rgb)
    return i, bool(internal and external)


def ask(g, seed):
    return delivery(g, build(g, seed))


def trial(i):
    seed = 5100000 + i
    g, text, term, phrase, refs = cases(i)
    z = [parse(t) for t in text]
    legacy_accept = []
    for t in text:
        try:
            legacy(t)
            legacy_accept.append(True)
        except ValueError:
            legacy_accept.append(False)
    fidelity = [v["status"] == "interpreted" and v["goals"] == [g] for v in z]
    parsed = parse(phrase)
    goals = parsed["goals"]
    common = witness(goals)
    hidden = rng(seed, "reply").randrange(2)
    choice = goals[hidden] if len(goals) == 2 else None

    def perform(a):
        if a is None:
            return False
        return judge(refs[hidden], ask(a, seed))

    shared = common is not None and all(judge(ref, ask(common, seed)) for ref in refs)
    amb = dict(
        overlap=i % 2 == 0,
        shared=shared,
        asked=common is None,
        clarified=choice == refs[hidden],
        first=perform(goals[0] if goals else None),
        ranked=perform(common or (goals[-1] if goals else None)),
        always=perform(choice),
        adaptive=perform(common or choice),
    )
    ps = build(g, seed)

    def end(v):
        return v["status"] == "interpreted" and judge(g, ask(v["goals"][0], seed))

    hard = {}
    for method in ("aware", "free", "local", "grid", "coherent"):
        good = []
        shapes = set()
        series = []
        for j in range(64):
            p = build(g, seed, j, method)
            if valid(g, p):
                good.append(j)
                shapes.add(tuple((round(x.x / 20), round(x.y / 20), x.warm) for x in p))
            if j + 1 in B:
                series.append([len(good), len(shapes)])
        hard[method] = series
    left = min(range(len(ps)), key=lambda h: ps[h].x)
    edited = tuple(
        replace(p, warm=not p.warm) if j == left else p for j, p in enumerate(ps)
    )
    rebuilt = build(g, seed + 10000)
    rebuilt = tuple(replace(p, warm=edited[j].warm) for j, p in enumerate(rebuilt))
    changed_goal = replace(g, tone="any")

    def check(p):
        obs = observe(delivery(g, p))
        return judge(changed_goal, delivery(g, p)) and all(
            any(
                abs(u.x - v.x) < 0.5 and abs(u.y - v.y) < 0.5 and u.warm == v.warm
                for v, _ in obs
            )
            for u in edited
        )

    edit = [
        len(ps) - 1,
        *[
            sum(p[j] == ps[j] for j in range(len(ps)) if j != left)
            for p in (edited, rebuilt)
        ],
        check(edited),
        check(rebuilt),
    ]
    fault = ("shift", "swap", "occlude")[i % 3]
    repairs = [judge(g, delivery(g, ps, fault, fix)) for fix in (False, True)]
    costs = {}
    for key in rng(seed, "timing").sample(["analytical", "preview"], 2):
        c = cpu()
        t = wall()
        winner, ok = route(g, seed, key == "preview")
        costs[key] = [wall() - t, cpu() - c, winner, ok]
    return dict(
        seed=seed,
        goal=asdict(g),
        fidelity=fidelity,
        legacy=legacy_accept,
        mixed=[
            z[3]["status"] == "interpreted",
            z[3]["unsupported"] == term.split() and z[3]["goals"] == [g],
            z[3]["goals"] == [g],
        ],
        amb=amb,
        typed=judge(g, delivery(g, ps)),
        end=[end(v) for v in z],
        hard=hard,
        edit=edit,
        fault=fault,
        repair=repairs,
        lost=judge(g, delivery(g, ps, "lost", True)),
        costs=costs,
    )


def records(n, run=False):
    if type(n) != int or not 1 <= n <= 99999:
        raise ValueError("number")
    path = BASE / "f34" / str(n)
    key = digest(
        encode(
            signature(
                ["docs/f34-protocol.md"]
                + [
                    "experiments/" + name + ".py"
                    for name in (
                        "f34_art",
                        "f34_text",
                        "f34_trial",
                        "f34_reference",
                        "f12_core",
                        "o1_art",
                        "f12_gallery",
                        "b31_world",
                        "language",
                    )
                ]
            )
        )
    )
    rows = []
    with exclusive(path / "lock"):
        if run:
            for v in (True, False):
                route(Goal("flowers", 5), 112, v)
        for i in range(48):
            f = path / f"{i}.bin"
            tag = key + str(i)
            if run and not f.exists():
                save(f, tag, trial(i))
            r = read(f, tag)
            assert r["seed"] == 5100000 + i
            rows.append(r)
    return key, rows
