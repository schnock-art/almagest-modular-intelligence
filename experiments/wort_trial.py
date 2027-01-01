# SPDX-License-Identifier: MPL-2.0
from dataclasses import asdict
from time import perf_counter_ns as now
from iris_world import catalog, VOC, worlds, solve, oracle, check, typed
from wort import lexicon, parse, candidates, linear, interpret, cue
from wort_panel import rows, names
from wort_flower import trial
from rose_history import pack

GRAPH = ["graph", "hybrid"]
BASE = ["literal", "pronoun", "grammar", "flat", "slot", "rule", "role"]


def predictions(q, d, m):
    routes = m.routes(q)
    return {
        **{k: linear(q, k) for k in BASE[:3]},
        **{k: routes[k] for k in BASE[3:]},
        **{k: interpret(q, d, k, m) for k in GRAPH},
    }


def develop(models):
    d = lexicon()
    score = dict.fromkeys(GRAPH + BASE, 0)
    for q, g, b, f in rows("dev"):
        for m in models:
            for k, v in predictions(q, d, m).items():
                score[k] += int(v == g)
    return dict(
        score=score,
        graph=max(GRAPH, key=score.get),
        base=max(BASE, key=score.get),
        n=576 * len(models),
    )


def read_panel(panel, m, choice, training):
    d = lexicon()
    result = []
    for j, (q, g, b, f) in enumerate(rows(panel)):
        s = parse(q, d)
        z = predictions(q, d, m)
        p = z[choice["graph"]]
        rank = training.get(str(cue(q)), [0, 0])
        z["cue"] = candidates(s, 1, "learned", rank[1] > rank[0])[0]
        z["blind"] = interpret(q, d, choice["graph"], m, True)
        docs = worlds("wort/" + panel + "/" + str(j))
        outputs = [solve(p, x) for x in docs] if p else []
        check(not p or outputs == [oracle(p, x) for x in docs], "execution")
        result.append(
            dict(
                q=q,
                g=g,
                b=b,
                f=f,
                z=z,
                s=asdict(s),
                plan=typed(p) if p else None,
                outputs=outputs,
                agreement=bool(outputs) and outputs == [oracle(g, x) for x in docs],
            )
        )
    return result


def risks(panel):
    d = lexicon()
    out = []
    for i, g in enumerate(catalog(96)):
        o, t, a, r, h = g
        prefix = (
            ["how many", "are there any", "are there no"][o]
            + " "
            + VOC[1][t]
            + " objects "
        )
        suffix = " of the " + VOC[2][a] + " object"
        x, y = VOC[3][r], VOC[3][1 - r]
        for kind, body in zip(
            ["unique", "or", "negation", "exclusion", "conflict", "missing"],
            [
                x,
                x + " or " + y,
                "not " + x,
                x,
                x + " and " + y,
                "outboard" if r else "inboard",
            ],
        ):
            q = (
                {
                    "Smoke": "here, ",
                    "protected": "given the display, ",
                    "confirmation": "in this view, ",
                }[panel]
                + prefix
                + body
                + suffix
                + (" excluding cubes" if kind == "exclusion" else "")
            )
            start = now()
            s = parse(q, d)
            parsed = now() - start
            runs = {}
            for method in ["index", "full", "flat"]:
                for k in [1, 2, 4, 8, 16]:
                    start = now()
                    p, c = candidates(s, k, method)
                    runs[method + str(k)] = dict(p=p, **c, ns=now() - start)
            start = now()
            docs = worlds("wort/risk/" + panel + str(i))
            consequences = [[solve(v, w) for w in docs] for v in runs["index4"]["p"]]
            out.append(
                dict(
                    q=q,
                    g=g,
                    kind=kind,
                    runs=runs,
                    consequences=consequences,
                    validation=now() - start,
                    parse=parsed,
                )
            )
    return out


def flowers(panel):
    return [
        dict(
            word=w,
            c=c,
            n=n,
            arms={
                k: trial(w, c, n, k)
                for k in ["structured", "natural", "absent", "dictionary"]
            },
        )
        for w, c, n in names(panel)
    ]


def timing(panel, m, choice):
    requests = [q for q, *_ in rows(panel)][:96]
    out = {}
    for k in [1, 10, 100, "slot", "grammar"]:
        start = now()
        d = lexicon(k) if isinstance(k, int) else {}
        startup = now() - start

        def run(q):
            if k == "slot":
                return m.slot(q)
            if k == "grammar":
                return linear(q, "grammar")
            return interpret(q, d, choice["graph"], m)

        answers = list(map(run, requests))
        times = []
        for _ in range(5):
            for i, q in enumerate(requests):
                start = now()
                v = run(q)
                times.append(now() - start)
                check(v == answers[i], "unstable")
        out[str(k)] = dict(
            times=times,
            answers=answers,
            startup=startup,
            forms=len(d),
            storage=len(pack({w: list(map(asdict, v)) for w, v in d.items()})),
        )
    return out
