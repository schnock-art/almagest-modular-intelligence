# SPDX-License-Identifier: MPL-2.0
"""Procedural speakers and expected answers stay outside the reader."""

from random import Random
from time import perf_counter_ns
from statistics import mean
import json
import zlib

from l5d import COLOURS, Session, Voice, question, read
from lg4 import require


def history(r, n, held=False):
    a, b = r.sample(COLOURS, 2)
    first = r.randrange(n - 2) if n > 2 else 0
    rows = []
    for t in range(n - 1):
        x = r.choice(COLOURS)
        side = r.choice(["left", "right"])
        unit = r.choice(["cm", "mm"])
        v = str(r.randrange(1, 150))
        who = r.choice("AB")
        text, goal = r.choice(
            [
                (f"i observed {x}", ("observation", x)),
                (f"the rose is {side} of the iris", ("relation", side)),
                (f"measure {v} {unit}", ("measure", (v, unit))),
                (f"report limit {v} pages", ("limit", v)),
                (f"i meant {x}", ("meaning", x)),
                (f"only change the bottom row to {x}", ("bottom", x)),
                (f"i generally prefer {x}", ("prefer", x)),
            ]
        )
        if t == first:
            who, text, goal = "A", f"i want {a}", ("want", a)
        elif t == (first + n) // 2:
            who, text, goal = "A", f"i now want {b}", ("want", b)
        if held and r.random() < 0.25:
            text = r.choice(
                [
                    "please " + text,
                    text + " pls",
                    text.upper(),
                    f"it is {goal[1]} that i want"
                    if goal[0] == "want"
                    else text + " if possible",
                ]
            )
        rows.append((who, text, goal))
    return rows + [("A", "what colour did i originally ask for", ("ask", a))]


def run(lines, window=None):
    s = Session()
    answers = []
    for t, (who, text) in enumerate(lines):
        if window:
            s = Session()
            for speaker, old in lines[max(0, t - window + 1) : t]:
                s.say(old, speaker)
        answers.append(s.say(text, who))
    return answers


def longitudinal(r, i, scores):
    seed = r.getrandbits(64)
    for n in (2, 4, 8, 16, 32, 64, 128, 256):
        rows = history(Random(seed), n)
        lines = [(w, x) for w, x, _ in rows]
        expected = [e for _, _, e in rows]
        times = {}
        answers = {}
        for mode in ["inc", "full"] if i % 2 else ["full", "inc"]:
            if mode == "full" and n != 128:
                continue
            start = perf_counter_ns()
            answers[mode] = run(lines, None if mode == "inc" else n)
            times[mode] = perf_counter_ns() - start
        actual = answers["inc"]
        scores[f"complete{n}"] = int(expected == actual)
        scores[f"turn{n}"] = mean(x == y for x, y in zip(actual, expected))
        if n >= 16:
            for k in (1, 4, 8, 12, 256):
                scores[f"window{k}.{n}"] = int(run(lines[-k:])[-1] == expected[-1])
        if n == 128:
            require(actual == answers["full"], "rebuild mismatch")
            scores["F12"] = 1 - times["inc"] / times["full"]
            scores.update({k + "Ns": v for k, v in times.items()})
            raw = json.dumps(lines).encode()
            data = zlib.compress(raw)
            require(run(json.loads(zlib.decompress(data))) == actual)
            scores["byteRatio"] = len(data) / len(raw)
    held = history(r, 16, True)
    scores["heldProxy"] = int(
        run([(w, x) for w, x, _ in held]) == [e for _, _, e in held]
    )
    scores["F01"] = scores["complete16"]
    scores["F11"] = scores["F01"] - scores["complete128"]


FEATURES = (("red", "blue"), ("left", "right"), ("mm", "cm"), ("draft", "final"))


def describe(x):
    return " ".join(pair[x >> j & 1] for j, pair in enumerate(FEATURES))


def discover(text):
    found = []
    for clause in text.split(" or "):
        words = clause.split()
        if len(words) == 4 and all(w in pair for w, pair in zip(words, FEATURES)):
            found.append(
                sum(
                    pair.index(w) << j
                    for j, (w, pair) in enumerate(zip(words, FEATURES))
                )
            )
    return found


def clarify(r, scores):
    pool = r.sample(range(16), r.choice([2, 2, 3, 4, 5]))
    target = r.choice(pool)
    goal = r.randrange(4)
    text = " or ".join(map(describe, pool))
    if r.random() < 0.2:
        text = text.replace(" or ", " versus ", 1)
    found = discover(text)
    scores["proposed"] = int(target in found)
    scores["survived"] = int(target in set(found))
    for label, options in [("given", pool), ("read", found)]:
        for method in "never first last fixed0 fixed1 fixed2 fixed3 random split gain priced purpose look".split():
            name = label + "." + method
            remaining = options
            if method in ("first", "last"):
                remaining = options[:1] if method == "first" else options[-1:]
            elif method != "never" and len(options) > 1:
                q = question(options, method, r.getrandbits(32), goal)
                answer = "yes" if target >> q["axis"] & 1 else "no"
                response = read(answer)
                remaining = q["answers"][response == ("reply", "yes")]
                scores[name + ".cost"] = q["cost"]
                scores[name + ".useful"] = int(len(remaining) < len(options))
                scores[name + ".reply"] = int(response == ("reply", answer))
            else:
                for key in ("cost", "useful", "reply"):
                    scores[name + "." + key] = 0
            scores[name] = int(remaining == [target])
            scores[name + ".wrong"] = int(
                len(remaining) == 1 and target not in remaining
            )
            scores[name + ".open"] = int(len(remaining) != 1)
            scores[name + ".objective"] = int(
                {x >> goal & 1 for x in remaining} == {target >> goal & 1}
            )
            later = (goal + 1) % 4
            scores[name + ".later"] = int(
                {x >> later & 1 for x in remaining} == {target >> later & 1}
            )
            for key in ("cost", "useful", "reply"):
                scores.setdefault(name + "." + key, 0)
    # Same candidates, different consequences. Preserve the pool if only the output is unique.
    for axis in range(4):
        outcomes = {x >> axis & 1 for x in pool}
        ask = len(outcomes) > 1
        expected = target >> axis & 1
        reply = read("yes" if expected else "no")
        always = int(reply == ("reply", "yes"))
        result = always if ask else next(iter(outcomes))
        require(result == always == expected)
        scores[f"unnecessary{axis}"] = int(len(outcomes) == 1)
        scores[f"avoidable{axis}"] = int(ask and len(outcomes) == 1)


def lexical(r, seed, scores):
    a, b = (
        "bud" + format(seed, "x").translate(str.maketrans("0123456789", "ghijklmnop")),
        "pair",
    )
    n, m = r.sample(range(3, 10), 2)
    count = r.randint(2, 8)
    for engine in ("graph", "recursive", "flat"):
        v = Voice()
        events = [
            f"{a} means a red {n} petal flower",
            f"{b} means {count} {a}",
            "count petals in pair",
            "i observed yellow",
            f"{a} means a blue {m} petal flower",
            "count petals in pair",
        ]
        out = [v.apply(t, read(x), engine) for t, x in enumerate(events)]
        scores[engine] = int(
            out[2] == ("count", n * count)
            and out[-1] == ("count", m * count)
            and v.get("observation") == "yellow"
        )
    scores["F09"] = scores["graph"]


def revision(r, scores):
    a, b = r.sample(COLOURS, 2)
    exact = []
    wrong = []
    flat = []
    for stem, key in zip(
        ["i observed", "i meant", "i now want", "i generally prefer", "make it"],
        ["observation", "meaning", "want", "prefer", "once"],
    ):
        s = Session()
        s.say("i want " + a)
        s.say("i generally prefer " + a)
        s.say("i want " + a, "B")
        s.say(stem + " " + b)
        v = s.voices["A"]
        expected = b if key == "prefer" else a
        wrong.append(v.get("prefer") != expected)
        flat.append(b != expected)
        exact.append(
            v.get(key) == b and s.voices["B"].get("want") == a and not wrong[-1]
        )
    scores["revisionProxy"] = mean(exact)
    scores["H3"] = mean(flat) - mean(wrong) if all(exact) else -1
    pairs = [
        ("i osberved " + a, "observation"),
        ("i wnat " + a, "want"),
        ("iwant " + a, "want"),
        ("i generally perfer " + a, "prefer"),
        ("i meant " + a + " pls", "meaning"),
        ("i want " + a + " no " + b, "want"),
    ]
    for normal in (False, True):
        scores["repair" + str(normal)] = mean(
            read(x, normal) == (k, b if " no " in x else a) for x, k in pairs
        )
    scores["repairProxy"] = scores["repairTrue"] - scores["repairFalse"]
    protected = [
        ("do not save", ("permission", "no save")),
        ("don't do that", ("cancel", True)),
        ("only change the bottom row to blue", ("bottom", "blue")),
        ("do save", ("permission", "save")),
        ("i don't want red", ("exclude", "red")),
        ("do not change the right one", ("exclude", "right")),
        ("you may prepare but do not save", ("permission", "prepare only")),
    ]
    protected.extend(
        (f"measure {n} cm", ("measure", (n, "cm"))) for n in ("15", "150", "0.5", "5")
    )
    for normal in (False, True):
        results = [read(x, normal) for x, _ in protected]
        scores["wrong" + str(normal)] = mean(
            y[0] != "unsupported" and y != e for y, (_, e) in zip(results, protected)
        )
        scores["abstain" + str(normal)] = mean(y[0] == "unsupported" for y in results)
    scores["F08"] = scores["wrongTrue"]
    s = Session()
    s.say(f"i want {a} or {b}")
    policy = r.choice(["i refuse", "i don't know", "never mind", "yes", "no"])
    s.say(policy)
    wanted = {"yes": a, "no": b}.get(policy)
    scores["formation"] = int(s.voices["A"].get("want") == wanted)
    scores["formed"] = int(wanted is not None)
    scores["refused"] = int(policy == "i refuse")


def block(seed, i):
    r = Random(seed)
    scores = {}
    longitudinal(r, i, scores)
    clarify(Random(f"clarify/{seed}"), scores)
    lexical(r, seed, scores)
    revision(r, scores)
    diagnostic(Random(f"future/{seed}"), scores)
    return scores


def diagnostic(r, scores):
    # The request is sampled after the prefix. Retention cannot see which
    # speaker or evidence type will matter.
    s = Session()
    selected = Session()
    expected = {}
    for who in "AB":
        a, b, c = r.sample(COLOURS, 3)
        expected[who, "original"] = a
        expected[who, "observation"] = b
        for text in (
            "i want " + a,
            "i observed " + b,
            "i meant " + c,
            "i now want " + c,
            "she said it should be " + a,
            "what if it were " + a,
            "i think it was " + c,
        ):
            s.say(text, who)
            if read(text)[0] == "want":
                selected.say(text, who)
    who, key = r.choice(list(expected))
    query = (
        "what colour did i originally ask for"
        if key == "original"
        else "what did i last observe"
    )
    for mode, store in (("hybrid", s), ("intentOnly", selected)):
        scores["future." + mode] = int(
            store.say(query, who) == ("ask", expected[who, key])
        )
    s.say("only change the bottom row to red")
    s.say("only change the left flower in the bottom row to blue")
    s.say("you may prepare but do not save")
    v = s.voices["A"]
    scores["nested"] = int(
        v.get("bottom") == "red"
        and v.get("bottom.left") == "blue"
        and v.get("permission") == "prepare only"
    )
    # One surface name, independent senses and a revision that must not
    # propagate across voices. A one-copy group acts as a local synonym.
    for who, n in zip("AB", (4, 6)):
        s.say(f"sun means a blue {n} petal flower", who)
        s.say("star means 1 sun", who)
    s.say("sun means a red 8 petal flower")
    scores["speakerWords"] = int(
        [s.say("count petals in star", w)[1] for w in "AB"] == [8, 6]
    )
    # Preference forms only after comparing offered colours. The policy
    # ranks the available options and can revise on a new offer.
    rank = list(COLOURS)
    r.shuffle(rank)
    a, b, c = r.sample(COLOURS, 3)
    session = Session()

    def offer(x, y):
        session.say(f"i want {x} or {y}")
        session.say("yes" if rank.index(x) < rank.index(y) else "no")
        return session.voices["A"].get("want")

    initial = offer(a, b)
    final = offer(initial, c)
    scores["changedAfterOffer"] = int(initial != final)
    scores["converged"] = int(final == next(x for x in rank if x in (a, b, c)))
    # Literal versus edited, including interrupted, passive and informal forms.
    probes = [
        ("i want " + a + " no " + b, ("want", b)),
        ("i i want " + a, ("want", a)),
        ("i want uh " + a, ("want", a)),
        ("the iris is to the right of the rose", ("relation", "left")),
        ("blue pls", ("want", "blue")),
        ("i wnat " + b, ("want", b)),
        ("i prefer " + a, ("prefer", a)),
        ("i want " + a + " instead", ("want", a)),
    ]
    scores["variation"] = mean(read(q) == goal for q, goal in probes)
    scores["variationOpen"] = mean(read(q)[0] == "unsupported" for q, _ in probes)
