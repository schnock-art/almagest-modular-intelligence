# SPDX-License-Identifier: MPL-2.0
import sys
from collections import Counter
from random import Random
from time import perf_counter_ns as clock
from lc_language import decide, FUZZY, SIMPLE as BASIC
from lc_questions import plan, POLICIES, ADAPT, SIMPLE
from lc_world import cases, graded, episode, CHANNELS
from lc_preference import play
from m314_store import BASE, signature, save, read, digest, encode, exclusive

PANELS = dict(
    dev=(610000, 12), cal=(620000, 4), regression=(630000, 8), fresh=(640000, 160)
)


def collect(seed, selection=None):
    c = Counter()
    for pts, refs, op, truth in graded(seed):
        for m in FUZZY + BASIC + ("global",):
            c[m] += decide(pts, refs, op, m) in truth
    for f, k, (w, a, y) in cases(seed):

        def tally(key, row):
            for label, v in zip(
                ("ok", "covered", "asked", "cost", "left"), row, strict=True
            ):
                c[key + "_" + label] += v

        for m in POLICIES:
            p = plan(w, m, seed * 31 + f)
            r = episode(w, a, y, p)
            tally(k + "_" + m, r)
            if k == "balanced":
                tally("family" + str(f) + "_" + m, r)
                if selection and m == selection["adaptive"]:
                    for channel in CHANNELS:
                        rr = episode(w, a, y, p, channel)
                        tally("channel_" + channel, rr)
                        if channel == CHANNELS[(seed + f) % 6]:
                            tally("poor", rr)
                            c["failed"] += rr[2]
                            c["wrong"] += rr[1] - rr[0]
        if k == "shared":
            ids, answer, _ = plan(w, "never", seed)
            assert answer == y and len(ids) == 8
            c["retained"] += [i for i in ids if i == a] == [a]
            c["premature"] += ids[0] == a
        if k == "balanced" and selection:
            pair = ["simple", "adaptive"]
            Random(seed + f).shuffle(pair)
            elapsed = {}
            correct = []
            for label in pair:
                t = clock()
                view = {
                    **w,
                    "goal": list(w["goal"]),
                    "questions": [dict(q) for q in w["questions"]],
                }
                result = episode(view, a, y, plan(view, selection[label], seed))
                elapsed[label] = clock() - t
                correct.append(result[0])
                c[label + "_ns"] += elapsed[label]
            if all(correct):
                c["matched"] += 1
                for label in pair:
                    c["matched_" + label] += elapsed[label]
            for price in (0, 0.05, 0.2, 1):
                tally(f"price{price}", episode(w, a, y, plan(w, "net", seed, price)))
    for m in ("informative", "random", "abstract", "diverse", "revise"):
        for kind in (
            "stable",
            "partial",
            "tacit",
            "develop",
            "change",
            "unstable",
            "reject",
        ):
            row = play(seed, m, kind)
            c[kind + "_" + m] += row["identified"]
            if kind == "stable":
                c[m + "_turns"] = len(row["steps"])
            if kind == "develop":
                c["order_" + m] += row["final"] != play(seed, m, kind, True)["final"]
    return c


def select(rows):
    c = sum(map(Counter, rows), Counter())

    def quality(m):
        k = "balanced_" + m + "_"
        return c[k + "ok"], -c[k + "covered"], -c[k + "cost"]

    return dict(
        fuzzy=max(FUZZY, key=c.__getitem__),
        continuous=max(BASIC, key=c.__getitem__),
        adaptive=max(ADAPT, key=quality),
        simple=max(SIMPLE, key=quality),
    )


def records(n, panel, selection=None, run=False):
    if not __debug__ or not n.isascii() or not n.isdecimal() or not 1 <= int(n) <= 999:
        raise ValueError("run number or assertions")
    folder = BASE / "lc" / n / panel
    start, count = PANELS[panel]
    key = digest(
        encode(
            [
                sys.version,
                selection,
                signature(
                    [
                        "experiments/" + m + ".py"
                        for m in "lc_language lc_questions lc_world lc_preference lc_trial f12_core".split()
                    ]
                ),
            ]
        )
    )
    rows = []
    with exclusive(folder / "lock"):
        for seed in range(start, start + count):
            path = folder / f"{seed}.bin"
            if run and not path.exists():
                save(path, key + str(seed), collect(seed, selection))
            rows.append(read(path, key + str(seed)))
    return rows
