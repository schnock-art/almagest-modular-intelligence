# SPDX-License-Identifier: MPL-2.0
from time import perf_counter_ns as now
from wort import lexicon, tokens


def lexical():
    d = lexicon()
    rows = []
    for text, w, gold in [
        ("turn left", "left", "3/left"),
        ("two left", "left", "remaining"),
        ("she left", "left", "departure"),
        ("count cubes", "count", "0/count"),
        ("the count", "count", "quantity"),
        ("counts cubes", "counts", "0/count"),
        ("counted cubes", "counted", "0/count"),
        ("an orange", "orange", "fruit"),
        ("orange cube", "orange", "colour"),
        ("light box", "light", "weight"),
        ("the light", "light", "illumination"),
    ]:
        for mode in ["flat", "normalized", "graph", "context"]:
            start = now()
            form = w if mode == "flat" else w.removesuffix("ed")
            senses = d.get(form, [])
            if mode in ["flat", "normalized"]:
                senses = senses[:1]
            if mode == "context":
                pos = {
                    "two": "adj",
                    "she": "verb",
                    "the": "noun",
                    "an": "noun",
                    "turn": "prep",
                }.get(text.split()[0], "verb" if form.startswith("count") else "adj")
                senses = [s for s in senses if s.pos == pos]
            rows.append(
                dict(
                    text=text,
                    mode=mode,
                    ns=now() - start,
                    coverage=bool(senses),
                    recall=any(s.concept == gold for s in senses),
                    size=len(senses),
                    accepted=len(senses) == 1 and senses[0].supported,
                    correct=len(senses) == 1 and senses[0].concept == gold,
                )
            )
    return rows


def incremental():
    cached = []
    out = []
    for q in [
        "move",
        "move the red",
        "move the red flower",
        "move the red flower left",
        "move the red flower left of",
        "move the red flower left of the tree",
    ]:
        start = now()
        full = tokens(q)
        rebuilt = now() - start
        start = now()
        offset = cached[-1][1][1] if cached else 0
        cached.extend((w, (i + offset, j + offset)) for w, (i, j) in tokens(q[offset:]))
        if cached != full:
            raise ValueError("prefix drift")
        words = [x for x, _ in cached]
        choices = ["absolute", "relative"] if "of" not in words else ["relative"]
        out.append(
            dict(
                text=q,
                choices=choices,
                complete=words[-1] == "tree",
                preserved=offset,
                full=rebuilt,
                increment=now() - start,
                executed=False,
            )
        )
    return out


def scaling():
    from statistics import median
    from wort import parse, candidates, Sense

    out = []
    for axis in ["length", "degree", "ambiguity"]:
        for n in [1, 2, 4, 8, 16]:
            d = lexicon()
            d["left"] += [
                Sense("left", "noun", str(i), "unknown", supported=False)
                for i in range(n - 1 if axis == "degree" else 0)
            ]
            prefix = "here " * (n if axis == "length" else 1)
            relation = " or ".join(
                ["left", "right", "front", "behind"][
                    : min(4, n) if axis == "ambiguity" else 1
                ]
            )
            q = prefix + "count red objects " + relation + " of the green object"
            if axis == "ambiguity" and n > 4:
                continue
            times = []
            for _ in range(51):
                start = now()
                pool, counts = candidates(parse(q, d), 4)
                times.append(now() - start)
            out.append(
                dict(axis=axis, n=n, median=median(times[1:]), pool=pool, **counts)
            )
    return out
