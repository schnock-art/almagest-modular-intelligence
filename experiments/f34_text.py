"""A deliberately small constructive language. No external authority."""

import re
from dataclasses import dataclass, asdict, replace

KINDS = ("flowers", "suns", "tiles", "nodes")
NUMBERS = {"three": 3, "four": 4, "five": 5, "six": 6, "3": 3, "4": 4, "5": 5, "6": 6}
TONES = ("any", "warm", "cool", "mostly warm", "mostly cool")


@dataclass(frozen=True)
class Goal:
    kind: str
    count: int
    tone: str = "any"
    layout: str = "ring"
    span: str = "any"

    def __post_init__(self):
        if (
            self.kind not in KINDS
            or type(self.count) != int
            or not 3 <= self.count <= 6
            or self.tone not in TONES
            or self.layout not in ("ring", "row")
            or self.span not in ("any", "near", "wide")
        ):
            raise ValueError("goal scope")

    def record(self):
        return dict(
            schema="ami.f34.v1",
            requirements=asdict(self),
            mandatory=["kind", "count", "layout", "separate", "inside"]
            + (["tone"] if self.tone in ("warm", "cool") else []),
            graded=["tone"] * self.tone.startswith("mostly")
            + ["span"] * (self.span != "any"),
            free=["rotation within layout", "ornament"]
            + [k for k in ("tone", "span") if getattr(self, k) == "any"],
            frame="square, relative span",
            evidence="visible silhouette and core pixels",
            permission="local preview only",
        )


def parse(text):
    if type(text) != str or not 1 <= len(text) <= 256:
        raise ValueError("bounded request")
    t = " ".join(text.lower().rstrip(".!? ").split())
    slots = {}
    bindings = []
    unknown = []
    conflict = []
    questions = []

    def bind(field, value, phrase):
        if field in slots and slots[field] != value:
            conflict.append(field)
        slots[field] = value
        bindings.append([phrase, field, value])

    # Consume full constituents, including order. Never erase a residual clause.
    prefix = re.match(
        r"^(?:please )?(?:draw|make|create|arrange|place|show)(?: me)? (?:a garden with |a diagram with )?",
        t,
    )
    if prefix:
        t = t[prefix.end() :]
    else:
        unknown.append("missing construction verb")
    if prefix and "garden" in prefix[0]:
        bind("kind", "flowers", "garden")
    if prefix and "diagram" in prefix[0]:
        bind("kind", "nodes", "diagram")
    t = t.replace(", ", " ")
    grammar = {
        "in a ring": ("layout", "ring"),
        "in a row": ("layout", "row"),
        "around the centre": ("layout", "ring"),
        "in a circle": ("layout", "ring"),
        "side by side": ("layout", "row"),
        "near the centre": ("span", "near"),
        "far apart": ("span", "wide"),
        "widely spaced": ("span", "wide"),
        "close together": ("span", "near"),
        "not warm": ("tone", "cool"),
        "not cool": ("tone", "warm"),
        "predominantly warm": ("tone", "mostly warm"),
        "predominantly cool": ("tone", "mostly cool"),
    }
    grammar.update({k: ("count", v) for k, v in NUMBERS.items()})
    grammar.update({k: ("kind", k) for k in KINDS})
    grammar.update({k: ("tone", k) for k in TONES[1:]})
    grammar.update(
        {k: ("count", v) for k, v in [("a few", (3, 4)), ("several", (4, 5, 6))]}
    )
    grammar.update(
        {
            "in a row or a ring": ("layout", ("row", "ring")),
            "in a ring or a row": ("layout", ("ring", "row")),
            "warm or mostly warm": ("tone", ("mostly warm", "warm")),
            "cool or mostly cool": ("tone", ("mostly cool", "cool")),
            "warm or cool": ("tone", ("warm", "cool")),
        }
    )
    while t:
        word = next(
            (
                k
                for k in sorted(grammar, key=len, reverse=True)
                if t == k or t.startswith(k + " ")
            ),
            None,
        )
        if word is None:
            word, _, t = t.partition(" ")
            unknown.append(word)
            continue
        bind(*grammar[word], word)
        t = t[len(word) :].lstrip()
    for k in ("count", "kind"):
        if k not in slots:
            questions.append("Specify " + k)
    alternatives = [{}]
    for k, v in slots.items():
        values = v if type(v) == tuple else (v,)
        alternatives = [dict(a, **{k: q}) for a in alternatives for q in values]
        if len(values) > 1:
            questions.append("Which " + k + "? " + str(values))
    goals = (
        [Goal(**a) for a in alternatives]
        if "kind" in slots and "count" in slots and not conflict
        else []
    )
    if unknown:
        questions.append(
            "Which observable condition should represent "
            + repr(" ".join(unknown))
            + "?"
        )
    status = (
        "conflict"
        if conflict
        else "unsupported"
        if unknown
        else "missing"
        if not goals
        else "ambiguous"
        if len(goals) > 1
        else "interpreted"
    )
    return dict(
        source=text,
        status=status,
        bindings=bindings,
        unsupported=unknown,
        conflicts=conflict,
        questions=questions,
        goals=goals,
        defaults=["ring"] if "layout" not in slots else [],
    )


def witness(goals):
    # For these finite conjunctions, any common output has a canonical count/colour witness.
    if not goals:
        return None
    g = goals[0]
    if any(replace(a, tone=g.tone) != g for a in goals):
        return None
    for t in TONES:
        if all(a.tone in (t, "any", "mostly " + t) for a in goals):
            return replace(g, tone=t)
    return None
