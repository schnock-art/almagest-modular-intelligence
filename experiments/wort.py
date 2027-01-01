# SPDX-License-Identifier: MPL-2.0
"""Read-only English microgrammar. No access to panel labels."""

import re
from dataclasses import dataclass, asdict
from itertools import product
from iris_world import VOC, inverse, catalog, typed


@dataclass(frozen=True)
class Sense:
    lemma: str
    pos: str
    concept: str
    construction: str
    evidence: str = "authored/en/1"
    supported: bool = True
    language: str = "en"
    confidence: str = "unrated"


def lexicon(scale=1):
    d = {}
    for i, words in enumerate(VOC):
        for w in words:
            s = Sense(
                w.rstrip("s") if i == 4 else w,
                ["verb", "adj", "adj", "prep", "noun"][i],
                f"{i}/{w}",
                ["query", "entity", "entity", "edge", "entity"][i],
            )
            d.setdefault(w, []).append(s)
            if i == 4:
                d[s.lemma] = [s]
    for w, lemma, p, c in [
        ("left", "leave", "verb", "departure"),
        ("left", "left", "adj", "remaining"),
        ("count", "count", "noun", "quantity"),
        ("orange", "orange", "noun", "fruit"),
        ("orange", "orange", "adj", "colour"),
        ("light", "light", "noun", "illumination"),
        ("light", "light", "adj", "weight"),
    ]:
        d.setdefault(w, []).append(Sense(lemma, p, c, "unknown", supported=False))
    for w, lemma in [
        ("many", "count"),
        ("number", "count"),
        ("any", "exist"),
        ("no", "none"),
        ("counts", "count"),
    ]:
        d[w] = [d[lemma][0]]
    for i in range(len(d) * (scale - 1)):
        d[f"nonce{i}"] = [Sense(str(i), "noun", str(i), "unknown", supported=False)]
    return d


def tokens(q):
    return [(m.group(), m.span()) for m in re.finditer("[a-z0-9]+", q.lower())]


def cue(q):
    return tuple(
        w
        for w, _ in tokens(q)
        if w
        in (
            "them",
            "its",
            "their",
            "lies",
            "stand",
            "stands",
            "which",
            "where",
            "with",
            "has",
            "have",
            "are",
            "is",
            "by",
        )
    )


def train(rows):
    d = {}
    for q, g, b, *_ in rows:
        d.setdefault(str(cue(q)), [0, 0])[b] += 1
    return d


def linear(q, mode):
    w = q.lower().split()
    w = [x.strip(",.?:") for x in w]

    def find(words):
        return next((i for i, x in enumerate(w) if x in words), -1)

    t, a, r = find(VOC[1]), find(VOC[2]), find(VOC[3])
    if min(t, a, r) < 0:
        return None
    reverse = a < t
    if mode == "pronoun":
        reverse = "them" in w or "their" in w
    if mode == "grammar":
        reverse = (
            a < r < t
            or r < t
            and r < a
            and t < a
            or "them" in w[r:]
            or "their" in w[r:]
        )
        if "it" in w[r:] or "its" in w:
            reverse = False
        if "their" in w:
            reverse = True
        if ("has" in w or "have" in w) and "its" not in w and "their" not in w:
            reverse = t < a
    return (
        2 if "no" in w else 1 if "any" in w else 0,
        VOC[1].index(w[t]),
        VOC[2].index(w[a]),
        VOC[3].index(w[r]) ^ int(reverse),
        int("cubes" in w),
    )


@dataclass
class Sentence:
    spans: list
    edges: list
    targets: list
    anchors: list
    relations: list
    operations: list
    reverse: bool
    unresolved: list


def parse(q, d, blind=False):
    ts = tokens(q)
    w = [x for x, _ in ts]
    slots = [[] for _ in VOC]
    edges = []
    issues = []
    colors = []
    for i, x in enumerate(w):
        for s in d.get(x, ()):
            edges.append((i, s.concept))
            if not s.supported:
                continue
            k = int(s.concept[0])
            if k in (1, 2):
                colors.append(i)
                if blind:
                    k = 1 if len(colors) == 1 else 2
                elif w[i + 1 : i + 2] in (["objects"], ["cubes"]):
                    k = 1
                elif w[i + 1 : i + 2] == ["object"]:
                    k = 2
                else:
                    issues.append("noun")
            if s.lemma not in VOC[k] and k != 4:
                issues.append("type")
            else:
                slots[k].append(
                    (
                        i,
                        VOC[k].index(
                            x
                            if k == 4 and x in VOC[k]
                            else s.lemma + "s"
                            if k == 4
                            else s.lemma
                        ),
                    )
                )
    o, t, a, r, h = slots
    if any(
        x
        in (
            "orange",
            "light",
            "near",
            "between",
            "unless",
            "only",
            "all",
            "every",
            "other",
            "besides",
            "minus",
            "neither",
            "nor",
            "under",
            "over",
        )
        for x in w
    ):
        issues.append("unsupported constraint")
    if any(
        x in ("cube", "cubes") and (i == 0 or w[i - 1] not in VOC[1])
        for i, x in enumerate(w)
    ):
        issues.append("unbound shape")
    if not all((o, t, a, r)):
        issues.append("missing")
    if set(w) & set("not except excluding never neither without both and".split()):
        issues.append("scope")
    if "or" in w and len(r) < 2:
        issues.append("missing alternative")
    if len(r) > 1 and "or" not in w:
        issues.append("conflict")
    if len(o) != 1 or len(a) != 1 or len(t) != 1:
        issues.append("binding")
    rev = False
    if not issues:
        ti, ai, ri = t[0][0], a[0][0], r[0][0]
        # Possessive locatives name the coordinate frame, unlike subjects.
        if "its" in w[max(0, ri - 2) : ri]:
            rev = False
        elif "their" in w[max(0, ri - 2) : ri]:
            rev = True
        elif "them" in w[ri:]:
            rev = True
        elif "it" in w[ri:]:
            rev = False
        elif "has" in w or "have" in w:
            rev = ti < ai
        elif ri < min(ti, ai):
            rev = ti < ai
        else:
            rev = ai < ri and (ti > ri or ai > ti)
        edges.extend([(ai if rev else ti, "subject"), (ti if rev else ai, "reference")])
    return Sentence(
        ts,
        edges,
        [(v, int(w[i + 1 : i + 2] == ["cubes"])) for i, v in t],
        [v for _, v in a],
        [v for _, v in r],
        [v for _, v in o],
        rev,
        issues,
    )


def candidates(s, budget=4, method="index", rank=None):
    visits = len(s.spans)
    if s.unresolved:
        return [], dict(
            nodes=visits, edges=len(s.edges), generated=0, scored=0, action="reject"
        )
    orientations = [s.reverse]
    if method == "flat":
        orientations = [False, True]
    if method == "learned":
        orientations = [rank, not rank]
    pool = []
    exhaustive = method == "full"
    if exhaustive:
        stream = catalog(96)
    else:
        stream = (
            inverse((o, t, a, r, h)) if b else (o, t, a, r, h)
            for b, (t, h), a, r, o in product(
                orientations, s.targets, s.anchors, s.relations, s.operations
            )
        )
    scored = 0
    for g in stream:
        if not exhaustive and scored >= budget:
            break
        scored += 1
        o, t, a, r, h = g
        score = sum(
            (
                o in s.operations,
                (t, h) in s.targets,
                a in s.anchors,
                r ^ int(s.reverse) in s.relations,
            )
        )
        if score == 4 or method in ("learned", "flat"):
            if len(pool) < budget and g not in pool:
                pool.append(g)
    complete = len(pool) == len(set(s.relations)) and method not in ("learned", "flat")
    return pool, dict(
        nodes=visits + scored,
        edges=len(s.edges),
        generated=len(pool),
        scored=scored,
        action="preview" if complete and len(pool) == 1 else "clarify",
    )


def interpret(q, d, mode, model, blind=False):
    s = parse(q, d, blind)
    p, _ = candidates(s)
    if len(p) != 1:
        return None
    if mode == "hybrid":
        learned = model.slot(q)
        return (learned[0], *p[0][1:4], learned[4])
    return p[0]


def inspect_sentence(q):
    s = parse(q, lexicon())
    p, c = candidates(s)
    return dict(sentence=asdict(s), plans=[typed(g) for g in p], search=c)
