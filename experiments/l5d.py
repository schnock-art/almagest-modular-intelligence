# SPDX-License-Identifier: MPL-2.0
"""Inert, speaker-local dialogue. No files or execution ports."""

import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from math import log2
from random import Random

from i66_search import choose
from lg4 import Graph, recursive

COLOURS = ("blue", "red", "yellow", "purple")
C = "(" + "|".join(COLOURS) + ")"
RULES = {
    "observation": "i observed ",
    "meaning": "i meant ",
    "want": "i (?:now )?want ",
    "prefer": "i generally prefer ",
    "once": "make it (?:just this once )?",
    "uncertain": "i think it was ",
    "reported": "she said it should be ",
    "hypothetical": "what if it were ",
    "bottom": "only change the bottom row to ",
    "bottom.left": "only change the left flower in the bottom row to ",
}
FIXED = {
    "never mind": ("cancel", True),
    "don't do that": ("cancel", True),
    "the earlier measurement was incorrect": ("retract", True),
    "you may prepare but do not save": ("permission", "prepare only"),
    "do not save": ("permission", "no save"),
    "i refuse": ("refusal", True),
    "i don't know": ("unknown", True),
    "keep the left one": ("exclude", "left"),
    "don t change the left one tho": ("exclude", "left"),
    "what colour did i originally ask for": ("ask", "original"),
    "what did i last observe": ("ask", "observation"),
    "return to the original": ("restore", True),
    "preview": ("preview", True),
    "if the total exceeds twelve remove the smallest group": ("condition", 12),
}


def adjacent(a, b):
    return any(a[:i] + a[i : i + 2][::-1] + a[i + 2 :] == b for i in range(len(a) - 1))


def read(text, normal=True):
    s = " ".join(text.lower().strip(" .?!").split())
    if normal:
        # Closed repairs only in non-polarity slots.
        words = s.split()
        for i, w in enumerate(words):
            for target in ("observed", "generally", "prefer", "want", "those"):
                if adjacent(w, target):
                    words[i] = target
        s = " ".join(words)
        s = re.sub("^iwant ", "i want ", s)
        s = re.sub("^actually make those ", "i want ", s).removesuffix(" pls")
    if s in FIXED:
        return FIXED[s]
    for key, prefix in RULES.items():
        m = re.fullmatch(prefix + C, s)
        if m:
            return key, m[1]
    for pattern, kind in [
        ("make it " + C + " just this once", "once"),
        ("i want " + C + " no " + C, "want"),
        ("i want " + C + " or " + C, "alternatives"),
        ("([a-z]{1,32}) means a " + C + " ([3-9]) petal flower", "define"),
        ("([a-z]{1,32}) means ([1-8]) ([a-z]{1,32})", "group"),
        ("count petals in ([a-z]{1,32})", "count"),
        ("measure ([0-9]{1,4}(?:[.][0-9])?) (mm|cm)", "measure"),
        ("the rose is (left|right) of the iris", "relation"),
        ("report limit ([0-9]{1,4}) pages", "limit"),
        ("groups ([1-9]) and ([1-9])", "groups"),
        ("(yes|no)", "reply"),
    ]:
        m = re.fullmatch(pattern, s)
        if m:
            if kind == "want":
                return kind, m[2]
            return kind, m.groups() if len(m.groups()) > 1 else m[1]
    return "unsupported", None


@dataclass
class Voice:
    versions: dict = field(default_factory=lambda: defaultdict(list))
    rows: dict = field(default_factory=dict)
    graph: object = None

    def get(self, key):
        return self.versions[key][-1][1] if self.versions.get(key) else None

    def apply(self, turn, event, engine="graph"):
        kind, value = event

        def put(k, v):
            self.versions[k].append((turn, v))

        if kind == "unsupported":
            return event
        if kind in ("define", "group"):
            name, a, b = value
            row = ["flower", a, int(b)] if kind == "define" else ["group", [b, int(a)]]
            try:
                rows = {**self.rows, name: row}
                if engine == "graph":
                    if name in self.rows and self.rows[name][0] == row[0] == "flower":
                        # Validate before touching cached dependents.
                        Graph(rows)
                        self.graph.repair(name, row)
                    else:
                        self.graph = Graph(rows)
                else:
                    recursive(rows, ["group", [name, 1]])
                self.rows = rows
            except ValueError:
                return "unresolved", name
            put("word." + name, row)
        elif kind == "count":
            try:
                q = ["group", [value, 1]]
                if engine == "flat":
                    row = self.rows.get(value)
                    return kind, row[2] if row and row[0] == "flower" else None
                counts = self.graph.serve(q) if self.graph else recursive(self.rows, q)
                return kind, sum(v for k, v in counts.items() if k.endswith(" petals"))
            except ValueError:
                return "unresolved", value
        elif kind == "ask":
            if value == "original":
                return kind, self.versions["want"][0][1] if self.versions.get(
                    "want"
                ) else None
            return kind, self.get(value)
        elif kind == "preview":
            if self.get("alternatives"):
                return "unresolved", self.get("alternatives")
            result = self.get("once") or self.get("want") or self.get("prefer")
            if self.get("once"):
                put("once", None)
            return kind, result
        elif kind == "groups":
            nums = list(map(int, value))
            if self.get("condition") and sum(nums) > self.get("condition"):
                nums.remove(min(nums))
            put(kind, tuple(nums))
            return kind, sum(nums)
        elif kind == "restore":
            if not self.versions.get("want"):
                return "unresolved", None
            put("want", self.versions["want"][0][1])
        elif kind == "cancel":
            for key in (
                "want",
                "once",
                "alternatives",
                "bottom",
                "bottom.left",
                "condition",
            ):
                put(key, None)
        elif kind == "retract":
            put("observation", None)
        elif kind in ("reply", "refusal", "unknown"):
            options = self.get("alternatives")
            if kind == "reply" and not options:
                return "unresolved", None
            if kind == "reply":
                put("want", options[value == "no"])
            put("alternatives", None)
        else:
            if kind == "want" and self.get("alternatives"):
                put("alternatives", None)
            put(kind, value)
        return event


class Session:
    def __init__(self):
        self.voices = defaultdict(Voice)
        self.history = []

    def say(self, text, who="A"):
        event = read(text)
        result = self.voices[who].apply(len(self.history) + 1, event)
        self.history.append((who, text, event, result))
        return result

    def replay(self, omit=0):
        copy = Session()
        for i, (who, text, _, _) in enumerate(self.history, 1):
            if i != omit:
                copy.say(text, who)
        return copy


def question(pool, method="split", seed=0, goal=0):
    # Each bit is a yes/no property. No access to a response or target.
    if method.startswith("fixed"):
        index = int(method[-1])
    else:
        options = [i for i in range(4) if len({x >> i & 1 for x in pool}) > 1]
        index, _ = choose(
            method, [(x, 1, []) for x in pool], [], {}, options, goal, Random(seed), 0
        )
    groups = [[x for x in pool if x >> index & 1 == y] for y in range(2)]
    p = [len(g) / len(pool) for g in groups]
    return dict(
        axis=index,
        cost=1 + index,
        answers=groups,
        bits=-sum(x * log2(x) for x in p if x),
        eliminated=len(pool) * (1 - sum(x * x for x in p)),
        purpose=index == goal,
    )


if __name__ == "__main__":
    state = Session()
    print("Local simulation. A: or B: | /history /state /undo N /replay /reset /quit")
    for line in sys.stdin:
        line = line.strip()
        if line == "/quit":
            break
        if line == "/reset":
            state = Session()
        elif line == "/history":
            print(state.history)
        elif line == "/replay":
            state = state.replay()
        elif re.fullmatch("/undo [0-9]{1,5}", line):
            state = state.replay(int(line.split()[1]))
        elif line == "/state":
            for name, voice in state.voices.items():
                print(name, dict(voice.versions))
        elif len(line) <= 256 and len(state.history) < 256:
            who, phrase = (
                (line[0], line[2:]) if line.startswith(("A:", "B:")) else ("A", line)
            )
            print(state.say(phrase, who))
            voice = state.voices[who]
            print(
                "changed",
                [
                    k
                    for k, v in voice.versions.items()
                    if v[-1][0] == len(state.history)
                ],
            )
            if voice.get("alternatives"):
                print("Different colours. First option?", voice.get("alternatives"))
        else:
            print("Session or utterance limit")
