"""Local feedback and the thirteenth exhibition. No dynamic code or user SVG."""

from dataclasses import asdict
from math import tau, cos, sin
from time import perf_counter_ns as clock
import json
from f12_gallery import paper, disk, curve
from f12_core import mark, svg, RED, BLUE, GOLD, INK, WHITE, raster, np
from m314_store import ROOT, digest
from i_study import send
from sk_trial import (
    teach,
    problem,
    execute,
    reconstruct,
    offer,
    Host,
    binding,
    factory,
    local,
    flip,
    rng,
)
from sk_cli import review

DEST = ROOT / "docs/sk-gallery"
SEED = 7600000


def rosette(values, style):
    bg, edge, petal, vein = [
        (INK, GOLD, BLUE, WHITE),
        (WHITE, INK, GOLD, RED),
        (GOLD, INK, WHITE, BLUE),
        (BLUE, WHITE, INK, GOLD),
    ][style % 4]
    m = paper(bg)
    for r in (112, 117, 121):
        m.append(disk(128, 128, r, "none", edge, 1))
    for i, on in enumerate(values):
        s = rng(SEED, "apprentice", style, i)
        a = tau * i / 8 - tau / 4
        bend = s.uniform(-13, 13) + (style % 3 - 1) * 8
        length = 107 if on else 82
        m.append(mark("polygon", curve(128, 128, a, length, 24, bend), petal, edge, 1))
        m.append(
            mark(
                "polygon",
                curve(128, 128, a, length * 0.86, 13, bend * 0.85),
                bg,
                vein,
                1,
            )
        )
        m.append(mark("polygon", curve(128, 128, a, length * 0.6, 7, bend * 0.7), edge))
        t = a + tau / 16
        m.append(mark("polygon", curve(128, 128, t, s.uniform(67, 98), 6, -bend), vein))
        x, y = 128 + 97 * cos(a), 128 + 97 * sin(a)
        m.extend(
            [disk(x, y, 10, INK, edge, 1), disk(x, y, 6, RED if on else BLUE, WHITE, 1)]
        )
    m.extend(
        [
            disk(128, 128, 25, bg, edge, 2),
            disk(128, 128, 17, edge),
            disk(128, 128, 10, petal),
        ]
    )
    for i in range(8):
        a = tau * i / 8
        m.append(disk(128 + 21 * cos(a), 128 + 21 * sin(a), 2, vein))
    return svg(m)


def visible(blob):
    # No access to the plans or lesson. Read colour only inside eight framed medallions.
    rgb = raster(blob)
    out = []
    for j in range(8):
        a = tau * j / 8 - tau / 4
        x, y = round(128 + 97 * cos(a)), round(128 + 97 * sin(a))
        patch = rgb[y - 3 : y + 3, x - 3 : x + 3]
        votes = [
            int(np.all(patch == c, axis=2).sum())
            for c in ((36, 75, 192), (211, 39, 72))
        ]
        if max(votes) < 30:
            raise ValueError("uncertain readback")
        out.append(int(votes[1] > votes[0]))
    return out


def story():
    teacher, ref, school, pool, val, test = problem(SEED, "if")
    h = Host("studio")
    w = factory("Iris", 13)
    pre = w.snapshot()
    checks = tuple((x, ref(x)) for x in val)
    first = [(x, execute(teacher, x)) for x in pool if execute(teacher, x)][:4]
    rough = reconstruct(first)
    correction = next(x for x in pool if execute(teacher, x) != execute(rough, x))
    lesson = first + [(correction, execute(teacher, correction))]
    remaining = [x for x in pool if x not in dict(lesson)]
    _, questions, _, _ = teach(
        "student", remaining, lambda x, taught=teacher: execute(taught, x), 16, lesson
    )
    lesson += questions
    learned = reconstruct(lesson)

    def panel(code, states):
        return [execute(code, x) for x in states]

    master = panel(teacher, school[:8])
    demo = panel(teacher, [x for x, _ in lesson[:8]])
    false = offer(flip(teacher), "Aster")
    del teacher
    assert not local(w, h, false, checks)
    assert w.snapshot() == pre
    p = offer(
        learned,
        "Iris",
        lineage=("Aster",),
        disclosure="share",
        revision=2,
        explanation=learned[0],
    )
    assert local(w, h, p, checks)
    assert w.use(h, test[0]) is None

    def perform(actor, passport):
        h.grant(actor.name, "answer", binding(passport), 32)
        return [actor.use(h, x) for x in test]

    answers = perform(w, p)
    assert answers == [ref(x) for x in test]
    h.grant(w.name, "teach", binding(p), 1)
    descendant = w.use(h, op="teach")
    child = factory("Linden", 7)
    child_checks = tuple((x, ref(x)) for x in remaining if x not in dict(lesson))[:16]
    assert local(child, h, descendant, child_checks)
    inherited = perform(child, descendant)
    assert inherited == answers
    w.rollback()
    assert w.snapshot() == pre and w.use(h, test[0]) is None
    panels = {}

    def add(name, inputs, bits, style):
        blob = rosette(bits, style)
        actual = visible(blob)
        assert actual == bits
        panels[name] = dict(
            inputs=inputs,
            readback=actual,
            style=style,
            hash=digest(blob),
            matches=sum(ref(x) == v for x, v in zip(inputs, actual)),
        )

    add("master", school[:8], master, 0)
    add("before", school[:8], [0] * 8, 0)
    add("demonstration", [x for x, _ in lesson[:8]], demo, 1)
    ids = [correction] + [x for x in pool if x != correction][:7]
    add("attempt", ids, panel(rough, ids), 2)
    add(
        "correction",
        ids,
        [dict(lesson[:5]).get(x, execute(reconstruct(lesson[:5]), x)) for x in ids],
        2,
    )
    add("independent", test[:8], answers[:8], 0)
    for j in range(3):
        peer = factory("apprentice-" + str(j), 50 + j)
        rebuilt = offer(reconstruct(lesson), peer.name, lineage=("Aster",))
        assert local(peer, h, rebuilt, checks)
        own = perform(peer, rebuilt)
        assert own == answers
        add("individual" + str(j), test[8:16], own[8:16], j + 1)
    add("descendant", test[-8:], inherited[-8:], 3)
    add("misleading", val[:8], panel(false.code, val[:8]), 0)
    return dict(
        seed=SEED,
        initial=pre,
        teacher="Aster",
        student="Iris",
        baseline="always blue fallback",
        samples=lesson,
        misconception=rough,
        counterexample=correction,
        passport=asdict(p),
        rejected=asdict(false),
        teacher_removed=True,
        validation=[asdict(v) if hasattr(v, "status") else v for v in w.audit],
        descendant=asdict(descendant),
        authority=[asdict(v) for v in h.audit],
        correct=sum(ref(x) == v for x, v in zip(test, answers)),
        restored=w.snapshot() == pre,
        panels=panels,
    )


def gallery(write=False):
    data = story()
    for v in data["validation"]:
        if isinstance(v, dict):
            v.pop("elapsed_ns")
    for name, row in data["panels"].items():
        blob = rosette(row["readback"], row["style"])
        path = DEST / (name + ".svg")
        if write:
            _, actual = send(["sk", name], blob)
            with path.open("xb") as f:
                f.write(actual)
        if path.read_bytes() != blob:
            raise ValueError("changed artwork")
    path = DEST / "history.json"
    if write:
        with path.open("x") as f:
            json.dump(data, f, indent=2)
            f.write("\n")
    if json.loads(path.read_text()) != json.loads(json.dumps(data)):
        raise ValueError("changed catalogue")
    return {k: v["matches"] for k, v in data["panels"].items()}


def demo(command, op):
    if op == "gallery":
        return gallery()
    if op in ("compare", "generations"):
        return review(1)["school" if op == "compare" else "chains"]
    t = clock()
    r = story()
    r["elapsed_ns"] = clock() - t
    if op == "trace":
        return r
    fields = dict(
        inspect="initial passport rejected",
        passport="passport",
        offer="passport rejected",
        validate="validation correct",
        rollback="restored validation",
        teach="samples misconception counterexample",
        learn="initial teacher_removed passport correct",
        lineage="teacher student passport descendant",
    )
    if op not in fields:
        raise SystemExit("unsupported operation")
    return {k: r[k] for k in fields[op].split()}
