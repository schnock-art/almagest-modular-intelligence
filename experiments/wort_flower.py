# SPDX-License-Identifier: MPL-2.0
"""A private definition ledger and bounded geometric preview."""

import math
import re
from time import perf_counter_ns as now


class Book:
    def __init__(self):
        self.history = {}
        self.claims = {}

    def observe(self, instance, property_name, value, evidence):
        if value is not None and type(value) is not bool:
            raise ValueError("truth value")
        self.claims.setdefault((instance, property_name), []).append((value, evidence))

    def status(self, instance, property_name):
        records = self.claims.get((instance, property_name), [])
        if not records:
            return "missing"
        known = {v for v, _ in records if v is not None}
        if len(known) > 1:
            return "disputed"
        return str(next(iter(known))).lower() if known else "unknown"

    def links(self, w):
        d = self.history[w][-1]
        concept = f"flower/{w}/{d['version']}"
        return [
            (w, "denotes", concept),
            (w + "s", "plural", w),
            (concept, "kind", "flower"),
            (concept, "requires", d["color"]),
            (concept, "petals", d["petals"]),
            (concept, "source", d["source"]),
            (concept, "candidate capability", d["capability"]),
            ("preview/1", "requires", "local validated geometry"),
            ("preview/1", "authority", "none"),
        ]

    def teach(self, word, color, n, source):
        if (
            not re.fullmatch("[a-z]+", word)
            or color not in ("red", "purple", "yellow")
            or type(n) is not int
            or not 3 <= n <= 12
        ):
            raise ValueError("unsupported definition")
        self.history.setdefault(word, []).append(
            dict(
                kind="flower",
                color=color,
                petals=n,
                source=source,
                capability="preview/1",
                version=len(self.history.get(word, [])) + 1,
            )
        )

    def rollback(self, w, version):
        if not 1 <= version <= len(self.history[w]):
            raise ValueError("unknown revision")
        previous = self.history[w][version - 1]
        self.teach(w, previous["color"], previous["petals"], f"restore {version}")

    def read(self, text):
        m = re.fullmatch(
            r"a ([a-z]+) is a ([a-z]+) flower with ([a-z]+|\d+) petals\.", text.lower()
        )
        if not m:
            return False
        w, c, n = m.groups()
        words = "zero one two three four five six seven eight nine ten".split()
        if n not in words and not n.isdigit():
            return False
        self.teach(w, c, words.index(n) if n in words else int(n), text)
        return True

    def use(self, q):
        words = q.lower().rstrip("?.").split()
        entries = [
            (w, v[-1])
            for w, v in self.history.items()
            if v and (w in words or w + "s" in words)
        ]
        if len(entries) != 1:
            return "unknown"
        w, d = entries[0]
        n = d["petals"]
        text = " ".join(words)
        counts = {"a": 1, "two": 2, "three": 3, "four": 4}
        m = re.fullmatch(r"how many petals do (two|three|four) " + w + "s have", text)
        if m:
            return n * counts[m[1]]
        m = re.fullmatch(
            r"is a (blue|red|yellow|purple) flower with (seven|[0-9]+) petals a " + w,
            text,
        )
        if m:
            return m[1] == d["color"] and ("7" if m[2] == "seven" else m[2]) == str(n)
        m = re.fullmatch(
            r"does a " + w + r" necessarily have (seven|[0-9]+) petals", text
        )
        if m:
            return ("7" if m[1] == "seven" else m[1]) == str(n)
        m = re.fullmatch(
            r"draw (a|two|three|four) (?:(blue|red|yellow|purple) )?("
            + w
            + r"s?)( to the left of the largest blue flower)?",
            text,
        )
        if not m or (m[1] == "a") != (m[3] == w):
            return "unsupported"
        if m[2] and m[2] != d["color"]:
            return "contradiction"
        anchor = max(BLUE, key=lambda x: x[1])[0] if m[4] else None
        return [
            dict(
                kind=d["kind"],
                color=d["color"],
                anchor=anchor,
                x=(anchor or 240) - 60 * (i + 1),
                points=[
                    (
                        round(17 * math.cos(2 * math.pi * j / n), 5),
                        round(17 * math.sin(2 * math.pi * j / n), 5),
                    )
                    for j in range(n)
                ],
            )
            for i in range(counts[m[1]])
        ]


BLUE = [(280, 20), (220, 30)]


def tasks(w, n):
    return [
        f"draw a {w}",
        f"draw three {w}s",
        f"draw three {w}s to the left of the largest blue flower",
        f"how many petals do four {w}s have?",
        f"is a blue flower with {n} petals a {w}?",
        f"draw a blue {w}",
        f"does a {w} necessarily have {n} petals?",
    ]


def valid(i, v, c, n):
    if i >= 3:
        expected = [4 * n, False, "contradiction", True][i - 3]
        return type(v) is type(expected) and v == expected
    return (
        isinstance(v, list)
        and len(v) == [1, 3, 3][i]
        and len({z["x"] for z in v}) == len(v)
        and all(
            z["kind"] == "flower"
            and z["color"] == c
            and len(z["points"]) == n
            and len(set(map(tuple, z["points"]))) == n
            and all(abs(math.hypot(*p) - 17) < 0.001 for p in z["points"])
            and (i != 2 or z["anchor"] == 220 and z["x"] + 23 < 190)
            for z in v
        )
    )


def trial(w, c, n, mode):
    b = Book()
    start = now()
    if mode == "structured":
        b.teach(w, c, n, "supplied")
    if mode == "natural":
        b.read(f"A {w} is a {c} flower with {n} petals.")
    if mode == "dictionary":
        b.teach("flower", c, n, "substitution")
    update = now() - start
    out = [
        b.use(q.replace(w, "flower") if mode == "dictionary" else q)
        for q in tasks(w, n)
    ]
    return dict(
        update=update,
        ns=now() - start,
        outputs=out,
        verified=[valid(i, v, c, n) for i, v in enumerate(out)],
    )
