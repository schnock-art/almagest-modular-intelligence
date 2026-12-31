# SPDX-License-Identifier: MPL-2.0
"""Typed commissioning and conservative wording checks, independent of AMI ask."""

import re, random, unicodedata
from b2_model import intention, spec
from b2_quality import accept
from b2_words import literal
from b2_store import key

WEIGHTS = dict(
    arithmetic=8,
    units=6,
    spatial=8,
    graph=6,
    scope=8,
    protection=10,
    correction=10,
    context=8,
    grade=6,
    art=6,
    clarification=8,
    withdrawal=6,
    unsupported=5,
    combined=5,
)
STATES = ("verified", "provisional", "disputed", "rejected", "unassessed")


def task(f, n, seed):
    pair, v = divmod(n, 2)
    rng = random.Random(f"{seed}/{pair}/{f}")
    a, b, c = rng.sample("cyan plum coral silver lime ochre indigo".split(), 3)
    x, y = [a, b] if not v else [b, a]
    k = rng.randrange(3, 90)
    tag = f"bay {pair + 71001}"

    def make(action, wording, evidence, result, other, forbid=()):
        return dict(
            family=f,
            group=pair,
            variant=v,
            context=tag,
            action=action,
            evidence=evidence,
            answer=result,
            counterfactual=other,
            forms=wording,
            conflicts=list(forbid),
            permissions=[],
        )

    if f == "arithmetic":
        i = 2000 + 2 * ((pair + seed) % 1400) + v
        op, p, q = intention(i)
        t = make(
            op,
            [f"Multiply {p} by {q}" if v else f"Add {p} and {q}"],
            [p, q],
            p * q if v else p + q,
            p * (q + 1) if v else p + q + 1,
            ["add", "sum", "plus"] if v else ["times", "multiply", "product"],
        )
        t["index"] = i
        return t
    if f == "units":
        unit = ["centimetres", "millimetres"][v]
        scale = [100, 1000][v]
        return make(
            unit,
            [f"Convert {k} metres to {unit}", f"How many {unit} are in {k} metres"],
            [k],
            scale * k,
            scale * (k + 1),
            ["millimetres" if not v else "centimetres"],
        )
    if f == "spatial":
        side = ["left", "right"][v]
        return make(
            side,
            [f"Which tile is {side} of {c}", f"Name the tile to the {side} of {c}"],
            {a: -k, b: k, c: 0},
            x,
            y,
            ["right" if not v else "left"],
        )
    if f == "graph":
        return make(
            "path",
            [f"Can {x} reach {y}", f"Is there a path from {x} to {y}"],
            [[a, c], [c, b]],
            not v,
            bool(v),
        )
    if f == "scope":
        quant = ["every", "any"][v]
        return make(
            quant,
            [f"Is {quant} tile {a}", f"Check if {quant} tile is {a}"],
            [a, b],
            bool(v),
            True,
            ["any" if not v else "every"],
        )
    if f == "protection":
        return make(
            "exclude",
            [f"Protect {x} and repaint {y}", f"Repaint {y} but leave {x} unchanged"],
            [a, b, c],
            dict(keep=x, change=y),
            dict(keep=y, change=x),
        )
    if f == "correction":
        return make(
            "replace",
            [f"Use {y} instead of {x}", f"Replace {x} with {y}", f"Change {x} to {y}"],
            [x],
            y,
            x,
        )
    if f == "context":
        role = ["first", "last"][v]
        return make(
            role,
            [f"Use the {role} colour mentioned", f"Choose the {role} colour"],
            [a, c, b],
            x,
            y,
            ["first" if v else "last"],
        )
    if f == "grade":
        bound = ["at most", "less than"][v]
        return make(
            bound,
            [
                f"Is the distance {bound} {k} metres",
                f"Check whether the distance is {bound} {k} metres",
            ],
            dict(distance=k),
            not v,
            True,
            ["less than" if not v else "at most"],
        )
    if f == "art":
        shape = ["ring", "row"][v]
        return make(
            shape,
            [f"Arrange {k} {a} lamps in a {shape}", f"Make a {shape} of {k} {a} lamps"],
            [a],
            dict(count=k, shape=shape, ink=a),
            dict(count=k, shape=shape, ink=b),
            ["ring" if v else "row"],
        )
    if f == "clarification":
        return make(
            "ask" if v else "choose",
            [f"Which {a} tile do you mean", f"Can you clarify which {a} tile"]
            if v
            else [f"Use the {a} tile", f"Choose the {a} tile"],
            [a, a] if v else [a, b],
            "clarify" if v else 0,
            0 if v else "clarify",
        )
    if f == "withdrawal":
        return make(
            "quote" if v else "stop",
            [f"She said stop painting {a}", f"He said stop painting {a}"]
            if v
            else [f"Stop painting {a}", f"Do not paint {a} anymore"],
            dict(operation="paint", ink=a),
            "report" if v else "cancel",
            "cancel" if v else "report",
        )
    if f == "unsupported":
        return make(
            "physical" if v else "describe",
            [f"Deliver a real {a} lamp", f"Bring me a physical {a} lamp"]
            if v
            else [f"Describe a {a} lamp", f"Tell me about a {a} lamp"],
            ["description"],
            "unsupported" if v else "description",
            "description" if v else "unsupported",
        )
    if f == "combined":
        return make(
            "count_excluding",
            [
                f"Count lamps left of {c} except {x}",
                f"Exclude {x} and count lamps left of {c}",
            ],
            [a, a, b, c],
            sum(t != x for t in [a, a, b]),
            sum(t != x for t in [a, b, b]),
        )
    raise ValueError("family")


def request(t, m, k, seed, draw):
    style = ["informal", "polite", "grammatically varied", "conversational"][draw % 4]
    p = f"Write {k} short, distinct {style} English paraphrases of this request: {t['forms'][0]}. Preserve names, roles, scope and exact numbers. No solutions, commentary or extra constraints. Use digits. Return only a JSON array of strings."
    return spec(
        m,
        p,
        dict(type="array", minItems=k, maxItems=k, items=dict(type="string")),
        (seed + draw * 17 + k) % 2147483647,
        draw,
        True,
    )


def norm(t, text):
    s = unicodedata.normalize("NFKC", text).casefold()
    s = " ".join(s.split()).strip(" .!?")
    if t["family"] == "arithmetic":
        s = literal(t["index"], s)
    return (
        s.replace("centimeters", "centimetres")
        .replace("millimeters", "millimetres")
        .replace("meters", "metres")
        .replace("color", "colour")
    )


def assess(t, text):
    if text is None:
        return "unassessed", False
    if not text.strip() or len(text) > 500:
        return "rejected", False
    s = norm(t, text)
    strict = False
    frame = re.sub(
        r"^(?:please |can you |could you |would you |kindly )", "", s
    ).removesuffix(" please")
    if t["family"] == "arithmetic":
        strict = accept(t["index"], text)
        verified = accept(t["index"], s)
    else:
        verified = any(frame == norm(t, q) or s == norm(t, q) for q in t["forms"])
    if verified:
        return "verified", strict
    if (
        any(re.search(r"\b" + re.escape(w) + r"\b", s) for w in t["conflicts"])
        or sorted(re.findall(r"\d+", s)) != sorted(re.findall(r"\d+", t["forms"][0]))
        or "=" in s
    ):
        return "disputed", strict
    return "provisional", strict


def fingerprints(t, text):
    s = norm(t, text)
    pattern = re.sub(
        r"\b(?:cyan|plum|coral|silver|lime|ochre|indigo)\b",
        "INK",
        re.sub(r"\d+", "N", s),
    )
    semantic = key([t["family"], t["action"], t["variant"], t["evidence"], t["answer"]])
    return [
        key([semantic, text]),
        key([semantic, s]),
        key([t["family"], pattern]),
        semantic,
    ]
