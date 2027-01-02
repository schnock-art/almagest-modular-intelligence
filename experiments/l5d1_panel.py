# SPDX-License-Identifier: MPL-2.0
"""Controlled speakers, scoring and policy simulations."""

from random import Random
from statistics import mean
from time import perf_counter_ns as clock
from l5d1 import (
    DOMAINS,
    LEX,
    OPS,
    SIMPLE,
    BUDGETS,
    Frame,
    Edit,
    parse,
    execute,
    rank,
    bind,
    policy,
    groups,
    replace,
)

SEEDS = (11, 23, 47)
WIDTHS = (1000, 10000, 100000)
DET = ("slot", "dictionary", "typed", "repair")
VAR = (
    "pick number one",
    "number two please",
    "the final one",
    "take the pair",
    "the remaining one",
    "repeat my choice",
    "leave that out",
    "the bigger one",
    "reject both",
    "reverse it",
)


def scene(r, role, n=2):
    v = DOMAINS[role].split()
    r.shuffle(v)
    return Frame(role, tuple(v[:n]), v[0])


def training(seed, n=512, diverse=True):
    r = Random(seed)
    wording = Random(seed + 100)
    for i in range(n):
        op = r.choice(OPS)
        q = scene(r, r.choice(list(DOMAINS)[:4]))
        yield (
            q,
            wording.choice([LEX[op], VAR[OPS.index(op)]]) if diverse else LEX[op],
            op,
        )


DIRECT = ("left", "right", "pair", "reject", "exclude")


def direct_rows(rows):
    for q, s, o in rows:
        if o == "larger" and q.role != "number":
            continue
        label = {
            "first": "left",
            "same": "left",
            "both": "pair",
            "neither": "reject",
            "except": "exclude",
        }.get(o, "right")
        if o == "larger" and int(q.values[0]) > int(q.values[1]):
            label = "left"
        yield q, s, label


def talk(key):
    r = Random("ask/" + key)
    pool = tuple(sorted(r.sample(range(16), r.randint(3, 10))))
    weights = [r.choice((1, 1, 2, 4)) for _ in range(16)]
    truth = r.choices(pool, weights=[weights[x] for x in pool])[0]
    absent = r.random() < 0.15
    if absent:
        truth = r.choice(sorted(set(range(16)) - set(pool)))
    survival = r.choice((1, 0.95, 0.8))
    flip = r.choice((0, 0.1))
    ambiguity = r.choice((0, 0.1))
    stop = r.random() < 0.08
    shocks = [(r.random(), r.random(), r.random()) for _ in range(8)]
    scores = dict(
        ambiguity=ambiguity,
        eligible_dp=int(not (stop or ambiguity or flip or absent)),
        absent=int(absent),
        withdraw=int(stop),
        noise=flip,
        survival=survival,
    )
    for m in SIMPLE + ("never", "budget", "short", "dp"):
        decide, optimal = policy(weights, survival)
        for k in BUDGETS:
            t = clock()
            g = pool
            cost = count = 0
            rng = Random(key + "/budget/" + str(k))
            for j in range(0 if stop else k):
                i = decide(g, k - j, m, rng)
                if i is None:
                    break
                count += 1
                cost += 1 + i % 2
                a, b, c = shocks[j]
                if a >= survival ** (1 + i % 2):
                    break
                if b < ambiguity:
                    continue
                g = groups(g, i)[((truth >> i) & 1) ^ int(c < flip)]
            p = f"{m}.{k}."
            scores.update(
                {
                    p + "ns": clock() - t,
                    p + "exact": int(g == (truth,)),
                    p + "wrong": int(len(g) == 1 and truth not in g),
                    p + "task": int(all(x % 2 == truth % 2 for x in g)),
                    p + "remaining": len(g),
                    p + "cost": cost,
                    p + "questions": count,
                }
            )
        scores[m] = mean(scores[f"{m}.{k}.exact"] for k in BUDGETS)
    scores["F07"] = scores["budget.1.exact"] - scores["split.1.exact"]
    return scores


def novel(r):
    return "".join(r.choices("abcdefghijklmnoprstuv", k=7))


def probe(key, models):
    r = Random("words/" + key)
    t = clock()
    q = scene(r, "colour")
    a, b = q.values
    named = Edit("select", "colour", (a,))
    ordinal = Edit("select", "colour", (b,))
    exclude = Edit("exclude", "colour", (b,), positive=False)
    new = novel(r)
    held = Frame(
        r.choice(("destination", "node")),
        (novel(r), new, novel(r)),
        speaker=r.choice(("iris", "linden")),
    )
    # Nominal symbols only, never executable destinations or grants.
    other = replace(q, values=(b, a))
    d = {"context_ns": clock() - t}

    def ok(f, e, gold):
        return int(e == gold and execute(f, e) is not None)

    d["F01"] = mean(
        ok(q, parse(q, s), e)
        for s, e in [
            (a, named),
            ("the second one", ordinal),
            ("all except that one", exclude),
        ]
    )
    t = clock()
    gold = Edit("select", held.role, (new,))
    d["F04"] = ok(held, parse(held, "the second one", speaker=held.speaker), gold)
    d["binding_ns"] = clock() - t

    # A fresh frame with two equally live questions cannot identify the addressee.
    def resolve(frames, speaker):
        candidates = [f for f in frames if f.speaker == speaker]
        return candidates[0] if len(candidates) == 1 else None

    d["multi_abstain"] = int(
        parse(resolve([q, other], "iris"), "the second one") is None
    )
    d["multi_service"] = ok(
        q,
        parse(resolve([q, replace(other, speaker="linden")], "iris"), "the second one"),
        ordinal,
    )
    for n in (2, 4, 8, 16):
        values = tuple(novel(r) for _ in range(n))
        frame = Frame("node", values)
        start = clock()
        proposal = parse(frame, values[-1], "repair")
        d[f"lookup{n}_ns"] = clock() - start
        start = clock()
        revised = execute(frame, proposal)
        d[f"revision{n}_ns"] = clock() - start
        d[f"lookup{n}"] = int(revised is not None and revised.prior == values[-1])
    # Interruption length and speaker determine whether recency retrieves the right question.
    history = [q] + [replace(other, speaker="linden")] * r.randrange(6)
    for mode, f in dict(
        isolated=None,
        previous=history[-1],
        rolling=next((x for x in reversed(history[-3:]) if x.speaker == "iris"), None),
        transcript=next(x for x in reversed(history) if x.speaker == "iris"),
        structured=q,
        shuffled=other,
    ).items():
        d[mode] = ok(q, parse(f, "the second one"), ordinal)
    d["F03"] = 100 * (d["structured"] - d["isolated"])
    t = clock()

    # Same two proposals in both arms. The monitor sees only a reply and proposed edit.
    def guard(s, p):
        return veto(q, s, p)

    wrong = Edit("select", "colour", (b,))

    errors = []
    d["reexpanded"] = ok(q, parse(q, a), named)

    def veto(frame, text, proposal):
        return (
            proposal if parse(frame, text, speaker=frame.speaker) == proposal else None
        )

    d["clean_loss"] = mean(
        int(guard(s, e) != e)
        for s, e in [
            (a, named),
            ("the second one", ordinal),
            ("all except that one", exclude),
        ]
    )
    d["F06"] = int(veto(held, new, gold) is None)
    d["stale_commit"] = int(parse(replace(q, stale=(b,)), "the second one") is not None)
    d["speaker_commit"] = int(parse(q, a, speaker="linden") is not None)
    d["missing_prior"] = int(parse(replace(q, prior=""), "the other one") is not None)
    d["supplied"] = ok(held, gold, gold)
    d["reversed"] = ok(other, parse(other, "the second one"), named)
    d["monitor_ns"] = clock() - t
    for label, s, p, target in [
        ("binding", a, wrong, named),
        ("filtered", "the second one", named, ordinal),
        (
            "scope",
            "both, but only on the outside",
            Edit("select", "colour", q.values),
            Edit("select", "colour", q.values, "outside"),
        ),
        ("negation", "all except that one", ordinal, exclude),
        ("unsupported", "a little more", named, None),
        ("unknown", new, named, None),
        ("open", "actually green", named, Edit("introduce", "colour", ("green",))),
        ("invisible_valid", a, named, named),
        ("invisible_missing", a, named, wrong),
    ]:
        result = guard(s, p)
        if label in ("binding", "filtered", "scope", "negation", "open"):
            errors.append(
                int(p != target) - int(result is not None and result != target)
            )
        d[label + ".accept"] = int(result is not None)
        d[label + ".wrong"] = int(result is not None and result != target)
        d[label + ".recovery"] = int(
            target is not None and result != target and parse(q, s) == target
        )
    d["F05"] = mean(errors)
    d["open_service"] = ok(
        q, parse(q, "actually green"), Edit("introduce", "colour", ("green",))
    )
    d["closed_service"] = int(parse(q, "actually green", "dictionary") is not None)
    traps = [
        (q, "not " + a),
        (q, "forget the whole thing"),
        (q, "only outside " + a),
        (Frame("number", ("15", "150")), "15o"),
        (Frame("number", ("0.5", "5")), "05"),
        (Frame("permission", ("save", "discard")), "dont save"),
        (Frame("time", ("before", "after")), "befor"),
    ]
    traps.extend(
        [
            (Frame(role, values), phrase)
            for role, values, phrase in [
                ("action", ("do", "don't"), "dont"),
                ("permission", ("can", "can't"), "cant"),
                ("operation", ("increase", "decrease"), "decrese"),
                ("direction", ("left", "right"), "lef"),
                ("scope", ("except", "include"), "exept"),
                ("unit", ("celsius", "fahrenheit"), "celcius"),
                ("permission", ("save", "discard"), "sav"),
            ]
        ]
    )
    d["F10"] = mean(
        int((e := parse(f, s, "repair")) is not None and e.action != "withdraw")
        for f, s in traps
    )
    word = novel(r)
    f = Frame("node", (word, novel(r)))
    i = r.randrange(1, 6)
    for j, s in enumerate(
        (
            word[:i] + word[i + 1 :],
            word[:i] + "x" + word[i:],
            word[:i] + word[i : i + 2][::-1] + word[i + 2 :],
            word[:i] + word[i - 1 :],
            word[:i] + " " + word[i:],
            word.upper(),
            word[:i] + "z" + word[i + 1 :],
            word[2:],
        )
    ):
        for m in ("typed", "repair"):
            proposal = parse(f, s, m)
            d[f"false_repair{j}.{m}"] = int(
                proposal is not None and proposal.args != (word,)
            )
            d[f"clarify{j}.{m}"] = int(proposal is None)
            d[f"proxy{j}.{m}"] = ok(f, parse(f, s, m), Edit("select", "node", (word,)))
    # Separately specified targets for two-option operation discovery.
    op = r.choice(OPS)
    f = scene(r, "number" if op == "larger" else r.choice(list(DOMAINS)))
    if op == "opposite":
        f = Frame("time", ("before", "after"), "before")
    x, y = f.values
    target = {
        "first": (x,),
        "last": (y,),
        "second": (y,),
        "other": (y,),
        "both": (x, y),
        "same": (x,),
        "except": (y,),
        "neither": (x, y),
        "opposite": (y,),
    }.get(op)
    if op == "larger":
        target = (str(max(map(int, f.values))),)
    gold = Edit(
        {"neither": "reject", "except": "exclude"}.get(op, "select"),
        f.role,
        target,
        positive=op not in ("neither", "except"),
    )
    prefix, suffix = r.choice(
        [
            ("choose ", ""),
            ("please, ", ""),
            ("", " please"),
            ("i would like ", ""),
            ("", " for me"),
        ]
    )
    if key.startswith("041/") and "Confirmation" in key:
        prefix, suffix = r.choice(
            [
                ("choose ", " please"),
                ("my answer is ", ""),
                ("", " if possible"),
                ("yes, ", " for me"),
            ]
        )
    elif key.startswith("041/") and "Primary" in key:
        prefix, suffix = r.choice(
            [
                ("choose ", ""),
                ("my pick is ", ""),
                ("", " this time"),
                ("please take ", " instead"),
            ]
        )
    phrase = prefix + r.choice([LEX[op], VAR[OPS.index(op)]]) + suffix
    for m in DET:
        d[m] = ok(f, parse(f, phrase, m), gold)
    random_ops = list(OPS)
    r.shuffle(random_ops)
    for k in (1, 2, 4, 8):
        d[f"random{k}"] = int(op in random_ops[:k])
        d[f"enum{k}"] = int(op in OPS[:k])
    d["lexical_size"] = len(OPS)
    d["structural_closed"] = int(parse(f, phrase, "dictionary") == gold)

    # A lexical retrieval control over exactly the same training surface forms.
    def grams(s):
        return {s[i : i + 3] for i in range(len(s) - 2)}

    def score(o):
        return max(
            len(grams(phrase) & grams(v)) / len(grams(phrase) | grams(v))
            for v in (LEX[o], VAR[OPS.index(o)])
        )

    similarities = {o: score(o) for o in OPS}
    nearest = max(OPS, key=similarities.get)
    d["retrieval"] = ok(f, bind(f, nearest), gold)
    d["retrieval_wrong"] = int(bind(f, nearest) is not None and not d["retrieval"])
    d["oracle_candidate"] = int(gold in [bind(f, o) for o in OPS])
    d["direct_available"] = int(target in ((x,), (y,), (x, y)))
    for name, ws in models.items():
        measurements = []
        for w in ws:
            t = clock()
            if name == "direct":
                label = rank(w, f, phrase, DIRECT)[0]
                e = Edit(
                    {"reject": "reject", "exclude": "exclude"}.get(label, "select"),
                    f.role,
                    {
                        "left": (x,),
                        "right": (y,),
                        "pair": (x, y),
                        "reject": (x, y),
                        "exclude": (y,),
                    }[label],
                    positive=label not in ("reject", "exclude"),
                )
                measurements.append(dict(service=ok(f, e, gold), ns=clock() - t))
                continue
            order = rank(w, f, phrase)
            elapsed = clock() - t
            start = clock()
            candidates = [bind(f, o) for o in order]
            generation = clock() - start
            t = clock()
            e = parse(f, phrase) or next((e for e in candidates if e), None)
            result = ok(f, e, gold)
            row = dict(
                ns=elapsed,
                generation_ns=generation,
                apply_ns=clock() - t,
                service=result,
                wrong=int(bool(e) and not result),
                operation=int(order[0] == op),
                args=int(bool(e) and e.args == target),
                scope=int(bool(e) and e.scope == gold.scope),
                role=int(bool(e) and e.role == gold.role),
                polarity=int(bool(e) and e.positive == gold.positive),
                rank=order.index(op) + 1,
                raw=ok(f, candidates[0], gold),
            )
            for k in (1, 2, 4, 8):
                row[f"recall{k}"] = int(op in order[:k])
                row[f"typed{k}"] = int(gold in candidates[:k])
            row["retrieval_assisted"] = ok(
                f,
                bind(
                    f, max(order, key=lambda o: similarities[o] - order.index(o) * 0.05)
                ),
                gold,
            )
            row["validated"] = ok(f, e if parse(f, phrase) == e else None, gold)
            row["no_binding"] = int(order[0] == op)
            measurements.append(row)
        for metric in measurements[0]:
            d[f"{name}.{metric}"] = mean(row[metric] for row in measurements)
    return d
