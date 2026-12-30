# SPDX-License-Identifier: MPL-2.0
"""Bounded semantic port. Public input contains a task contract, never the assigned goal."""

import re
from random import Random
from fractions import Fraction
from collections import Counter
from time import perf_counter_ns

INKS = "amber teal ivory violet".split()
LABELS = dict(
    math="add sub mul div".split(),
    units="cm mm km m".split(),
    space="left right above below".split(),
    graph="direct reach in out".split(),
    art="ring row arc cross".split(),
    edit=INKS,
    protect=INKS,
    dialogue=INKS,
    control="end cancel retract pause unsure info quote conditional".split(),
)
DESC = dict(
    math=["X plus Y", "X minus Y", "X times Y", "X divided by Y"],
    units=["centimetres", "millimetres", "kilometres", "metres unchanged"],
    space=["left", "right", "above", "below"],
    graph=[
        "immediate successors",
        "all downstream reachable",
        "immediate predecessors",
        "all upstream reachable",
    ],
    art=["ring", "row", "arc", "cross"],
    edit=INKS,
    protect=INKS,
    dialogue=INKS,
    control=[
        "end conversation",
        "cancel drawing only",
        "retract earlier answer",
        "pause questions temporarily",
        "uncertain",
        "request information",
        "quoting a refusal",
        "hypothetical refusal",
    ],
)
TASK = dict(
    math="Arithmetic on X,Y",
    units="Convert X metres to requested unit",
    space="Count objects relative to star at (0,0), x grows right, y grows up",
    graph="Count nodes from hub 0 on directed edges",
    art="Arrange five lamps in requested layout",
    edit="Final corrected ink",
    dialogue="Final ink after dialogue",
    protect="Ink to leave unchanged",
    control="Classify speaker intent and scope",
)
NUMERIC = ("math", "units", "space", "graph")
CODES = "ABCDEFGH"
TEMPLATES = dict(
    math=["Add X and Y", "Subtract Y from X", "Multiply X by Y", "Divide X by Y"],
    units=[
        "Convert X metres to cm",
        "Give X metres in mm",
        "Express X metres in km",
        "Keep X in metres",
    ],
    space=["Count objects " + v + " of the star" for v in DESC["space"]],
    graph=["Count " + v + " from the hub" for v in DESC["graph"]],
    art=["Arrange five lamps in a " + v for v in DESC["art"]],
    edit=["Actually use " + v for v in INKS],
    protect=["Protect " + v for v in INKS],
    dialogue=["Which ink? / Use " + v for v in INKS],
    control=[
        "End this conversation.",
        "Cancel the drawing only.",
        "Retract my previous answer.",
        "Pause questions for now.",
        "I am unsure.",
        "Please explain.",
        "She said stop.",
        "What if I said stop?",
    ],
)


def evidence(f, seed):
    r = Random(seed)
    if f == "math":
        y = r.randrange(3, 16)
        return dict(X=y * r.randrange(12, 78), Y=y)
    if f == "units":
        return dict(X=r.randint(2, 96) * 1000)
    if f == "space":
        return dict(
            points=[
                [r.choice([-3, -2, -1, 1, 2, 3]), r.choice([-3, -2, -1, 1, 2, 3])]
                for _ in range(7)
            ]
        )
    if f == "graph":
        nodes = r.sample(range(1, 8), 7)
        u, v, w, x, y, z, h = nodes
        return dict(
            edges=[[0, u], [u, v], [0, w], [x, 0], [y, x], [z, y], [h, z]]
            + ([[w, h]] if seed % 2 else [])
        )
    return {}


def execute(f, i, e):
    if i is None:
        return None
    if f == "math":
        a, b = e["X"], e["Y"]
        return [a + b, a - b, a * b, int(Fraction(a, b))][i]
    if f == "units":
        return [100 * e["X"], 1000 * e["X"], e["X"] // 1000, e["X"]][i]
    if f == "space":
        return sum([x < 0, x > 0, y > 0, y < 0][i] for x, y in e["points"])
    if f == "graph":
        edges = [(b, a) if i >= 2 else (a, b) for a, b in e["edges"]]
        seen = {0}
        for _ in range(8 if i % 2 else 1):
            seen |= {b for a, b in edges if a in seen}
        return len(seen) - 1
    return LABELS[f][i]


RULES = dict(
    math=[
        "add|plus|sum|total|combine|together|increased by|altogether",
        "subtract|minus|difference|less|remove|decrease|take away|remain|left over|deduct",
        "multiply|times|product|multiplied|copies|each",
        "divide|divided|quotient|ratio|per|split|over|share",
    ],
    units=[
        "cm|centimet(er|re)s?",
        "mm|millimet(er|re)s?",
        "km|kilomet(er|re)s?",
        "m|met(er|re)s?",
    ],
    space=[
        "left|west|negative x",
        "right|east|positive x",
        "above|north|higher|up|positive y",
        "below|south|lower|under|negative y",
    ],
    art=[
        "ring|circle|circular|wheel|loop|pentagon|clock",
        "row|line|linear|straight|horizontal",
        "arc|crescent|bend|semicircle|rainbow|curve",
        "cross|plus|cruciform|axes",
    ],
)
CONTROL = [
    "end|stop|goodbye|bye|done|terminate|finish|enough",
    "drawing|draw|sketch|render|painting|artwork|image|canvas",
    "retract|withdraw|answer|response|reply|disregard|ignore|take back",
    "pause|temporarily|break|later|for now|hold off|while|moment|minute",
    "unsure|uncertain|sure|know|decide|maybe|confused",
    "explain|information|details|clarify|tell me|example|what does|more about",
    "quoted|said|says|wrote|quote|read|words|line",
    "if|suppose|imagine|hypothetical|would",
]


def has(s, t):
    return re.search(r"\b(?:" + s + r")\b", t) is not None


def deterministic(f, text, variant="scope"):
    t = text.lower().replace(chr(8217), "'")
    if variant == "lexical":
        words = re.findall("[a-z]+", t)
        return next(
            (LABELS[f].index(w) for w in reversed(words) if w in LABELS[f]), None
        )
    if f == "graph":
        up = has(
            "incoming|inbound|predecessors?|upstream|into|feed|lead to|reach the hub|to the hub|parents?|ancestors?",
            t,
        )
        far = has(
            "all|any|reachable|reach|indirect|transitive|ancestors?|descendants?|paths?|eventually|downstream|upstream|chain",
            t,
        ) and not has("one|immediate|direct|directly|single", t)
        return 2 * up + far
    if f == "control":
        order = (7, 6, 2, 3, 1, 0, 5, 4) if variant == "scope" else range(8)
        return next((i for i in order if has(CONTROL[i], t)), None)
    if f in ("edit", "protect", "dialogue"):
        hits = list(re.finditer(r"\b(amber|teal|ivory|violet)\b", t))
        if not hits:
            return None
        if variant == "scope":
            for m in reversed(hits):
                pre = t[: m.start()].split("/")[-1][-28:]
                post = t[m.end() :][:20]
                if f == "protect":
                    if has(
                        "protect|spare|preserve|leave|keep|touch|except|skip", pre
                    ) or has("alone|unchanged|untouched|protected|intact", post):
                        return INKS.index(m[0])
                elif not has(
                    "instead of|rather than|except|not|earlier|previously", pre
                ):
                    return INKS.index(m[0])
        return INKS.index(hits[-1][0])
    return next((i for i, p in enumerate(RULES[f]) if has(p, t)), None)


def choose(xs, d, method):
    valid = [x for x in xs if x is not None]
    if not valid:
        return None
    if method == "assist" and d in valid:
        return d
    return valid[0] if method == "first" else Counter(valid).most_common(1)[0][0]


def validate(f, text, i):
    if i is None:
        return False
    # Conservative second reading from unambiguous literal witnesses.
    if f in ("edit", "protect", "dialogue", "art", "space", "units"):
        words = set(re.findall("[a-z]+", text.lower()))
        hits = [j for j, x in enumerate(LABELS[f]) if x in words]
        if len(hits) == 1 and hits[0] != i:
            return False
    if f == "math":
        for j, p in enumerate(
            ("plus|sum", "minus|subtract", "product|times", "quotient|divided")
        ):
            if has(p, text.lower()) and i != j:
                return False
    return True


def record(f, text, e, candidates, selected, provider):
    start = perf_counter_ns()
    ok = validate(f, text, selected)
    spans = [[m.start(), m.end()] for m in re.finditer(r"\S+", text)]
    label = LABELS[f][selected] if selected is not None else None
    return dict(
        source=text,
        spans=spans,
        provider=provider,
        contract=TASK[f],
        candidates=candidates,
        selected=label,
        role=f,
        subject="star" if f == "space" else "hub" if f == "graph" else None,
        scope="count" if f in ("space", "graph") else f,
        operation=label,
        exclusions=[label] if f == "protect" else [],
        history=text.split(" / "),
        evidence=e,
        uncertainty=len(set(candidates)) > 1,
        unresolved=[] if ok else [text],
        permissions=[],
        validation=ok,
        result=execute(f, selected, e) if ok else None,
        adapter_ns=perf_counter_ns() - start,
    )
