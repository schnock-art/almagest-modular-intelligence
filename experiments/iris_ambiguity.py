# SPDX-License-Identifier: MPL-2.0
"""Bounded discovery, clarification and simulated consequences. No action authority."""

import re
from random import Random
from time import perf_counter_ns as now
from iris_world import VOC, worlds, oracle, solve, check

BUDGET = (1, 2, 4, 8, 16)
SLOT = ("operation", "colour", "anchor", "side", "shape")


def cases(smoke):
    rng = Random(170 if smoke else 171)
    for j in range(12 if smoke else 96):
        a = [
            j % 3,
            rng.randrange(4),
            rng.randrange(4),
            rng.randrange(2),
            rng.randrange(2),
        ]
        for family, axis in enumerate((1, 2, 3, 0, 4, 2, 3, 1, 3, 2)):
            g = a.copy()
            if axis == 0:
                g[0] = 1
            h = g.copy()
            h[axis] = (g[axis] ^ 1) if axis != 0 else 2
            opts = [VOC[k][v] for k, v in enumerate(g)]
            u, v = VOC[axis][g[axis]], VOC[axis][h[axis]]
            if rng.randrange(2):
                u, v = v, u
            opts[axis] = u + (" or " if smoke or family % 2 == 0 else " / ") + v
            if family == 5:
                opts[2] = "marker"
            if family == 6:
                opts[3] = "either side"
            if family == 7:
                opts[1] = u + " versus " + v
            if family == 8:
                opts[3] = "on one horizontal flank"
            if family == 9:
                opts[2] = "unspecified landmark"
            o, t, b, d, n = opts
            q = f"{o} {t} {n} {d} of the {b}"
            purpose = "now" if j % 2 else "paired"
            gold = [g, h]
            if family in (5, 9):
                gold = [g[:2] + [i] + g[3:] for i in range(4)]
            if family == 6:
                gold = [g[:3] + [i] + g[4:] for i in (0, 1)]
            if family == 7 and not smoke:
                q = "in this bed, " + q
            pick = rng.randrange(len(gold))
            reply = (
                ("use " + VOC[axis][gold[pick][axis]])
                if smoke
                else ("I meant " + VOC[axis][gold[pick][axis]] + " please")
            )
            yield dict(
                key=f"ask/{smoke}/{family}/{j}",
                q=q,
                purpose=purpose,
                gold=gold,
                chosen=gold[pick],
                reply=reply,
                axis=axis,
                f=family,
                problem="",
            )
        for k, suffix in enumerate(
            (
                " cancel",
                " unless authorised",
                " excluding protected flowers",
                " in metres",
                " before sunrise",
                " exactly five",
                " do not proceed",
                " keep forever",
                " and invert reachability",
                "",
                "",
            )
        ):
            yield dict(
                key=f"hold/{smoke}/{k}/{j}",
                q="count red objects left of the green" + suffix,
                purpose="paired",
                gold=[],
                chosen=None,
                reply="",
                axis=None,
                f=8 + k,
                problem="missing"
                if k == 9
                else "conflict"
                if k == 10
                else "unsupported",
            )


def observations(row):
    docs = worlds(row["key"])
    if row["problem"] == "missing":
        for o in docs[0]["objects"]:
            o.pop("color")
    if row["problem"] == "conflict":
        docs[0]["objects"][0]["color"] = "green"
        docs[0]["objects"][1]["color"] = "green"
    return docs


def options(q):
    tokens = set(re.findall("[a-z]+", q.lower()))
    common = {
        "or",
        "of",
        "the",
        "side",
        "either",
        "marker",
        "versus",
        "in",
        "this",
        "bed",
    }
    unknown = tokens - common - set(sum(VOC, []))
    pools = [set(j for j, w in enumerate(words) if w in tokens) for words in VOC]
    if "marker" in tokens:
        pools[2] = set(range(4))
    if "either" in tokens and "side" in tokens:
        pools[3] = {0, 1}
    valid = re.fullmatch(r"[a-zA-Z ,/]+", q) is not None
    return pools, valid and not unknown and all(pools)


def discover(model, q):
    ranked = model.ranking(q)
    pools, safe = options(q)
    compatible = [g for g in ranked if all(i in pool for i, pool in zip(g, pools))]
    # Prefer interpretations retaining every explicit slot. No scene or label input.
    rest = set(compatible)
    return (
        ranked,
        compatible + [g for g in ranked if g not in rest],
        len(compatible),
        safe,
    )


def investigate(candidates, expected_count, safe, docs, purpose):
    if (
        not safe
        or len(docs) != 2
        or purpose not in ("now", "paired")
        or not 0 < expected_count <= len(candidates)
    ):
        return "abstain", [], None
    relevant = candidates[:expected_count]
    paths = []
    try:
        for g in relevant:
            paths.append([solve(g, d)[1] for d in docs])
    except (ValueError, KeyError):
        return "abstain", [], None
    axes = [i for i in range(5) if len({g[i] for g in relevant}) > 1]
    scope = 1 if purpose == "now" else 2
    unique = {tuple(p[:scope]) for p in paths}
    return (
        ("clarify" if len(unique) > 1 else "preview"),
        paths,
        axes[0] if len(axes) == 1 else None,
    )


def reply_to(text, axis, candidates):
    if axis is None or not re.fullmatch("[a-zA-Z ]+", text):
        return None
    words = set(re.findall("[a-z]+", text.lower()))
    if words - {"i", "meant", "use", "please", "the"} - set(VOC[axis]):
        return None
    if words & {"stop", "cancel", "decline", "neither", "not", "no"}:
        return None
    matches = [g for g in candidates if VOC[axis][g[axis]] in words]
    return matches[0] if len(matches) == 1 else None


def trial(model, row):
    docs = observations(row)
    start = now()
    ranked, structured, n, safe = discover(model, row["q"])
    generation = now() - start
    shuffled = list(model.cats)
    Random(row["key"] + str(model.seed)).shuffle(shuffled)
    top = structured[:4]
    start = now()
    action, paths, axis = investigate(top, n, safe, docs, row["purpose"])
    elapsed = now() - start
    # Only now may the examiner consult required readings.
    gold = set(map(tuple, row["gold"]))
    scope = 1 if row["purpose"] == "now" else 2
    answers = {g: tuple(oracle(g, d)[1] for d in docs[:scope]) for g in gold}
    kind = (
        "hold"
        if not gold
        else "material"
        if len(set(answers.values())) > 1
        else "equivalent"
    )
    stats = {}
    for name, order in [
        ("structured", structured),
        ("raw", ranked),
        ("random", shuffled),
    ]:
        stats[name] = [
            [int(gold <= set(order[:k])), len(gold & set(order[:k]))] for k in BUDGET
        ]
    complete = bool(gold) and gold <= set(top[:n])
    immediate = bool(paths) and len({p[0] for p in paths}) == 1
    reply = None
    if action == "clarify":
        reply = reply_to(row["reply"], axis, top[:n])
        for decline in ("stop", "decline", "anything", "no " + row["reply"]):
            check(reply_to(decline, axis, top[:n]) is None, "withdrawal")
        if axis is not None:
            ambiguous = " or ".join(VOC[axis][g[axis]] for g in top[:n])
            check(reply_to(ambiguous, axis, top[:n]) is None, "ambiguous reply")
    success = bool(
        reply
        and reply == tuple(row["chosen"])
        and all(solve(reply, d) == oracle(reply, d) for d in docs)
    )
    preview = action == "preview"
    return dict(
        kind=kind,
        f=row["f"],
        action=action,
        complete=complete,
        stats=stats,
        immediate=immediate,
        detected=complete and action == "clarify",
        served=complete and preview and kind == "equivalent",
        reply=success,
        axis_ok=axis == row["axis"],
        question=f"Which {SLOT[axis]}?"
        if axis is not None and action == "clarify"
        else None,
        wrong=preview and (kind != "equivalent" or not complete),
        n=n,
        first=ranked[0] in gold,
        exhaustive=gold.issubset(ranked),
        ranked=[list(g) for g in top],
        paths=paths,
        ns=[generation, elapsed],
    )
