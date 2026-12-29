# SPDX-License-Identifier: MPL-2.0
"""Closed research grammar. No evaluation module, family index or answer."""

import re
from ling_graph import compile_goal, execute

VERBS = {
    "count": "count",
    "check": "check",
    "convert": "convert",
    "draw": "draw",
    "express": "convert",
    "test": "check",
    "tally": "count",
    "paint": "draw",
}
TAIL = r"(red|blue) (objects?|flowers?|valves?|lamps?|circles?)"
NUM = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6"}


def stem(word):
    return word.rstrip("s") + "s"


def candidates(text, lexical=False):
    if not isinstance(text, str) or not 0 < len(text) <= 384:
        raise ValueError("input")
    residual = []
    cut = re.search(r"\s+(?:and|unless|but|while)\b", text, re.I)
    core = text
    if cut:
        residual = [
            dict(
                span=[cut.start(), len(text)],
                text=text[cut.start() :],
                kind="unsupported",
                essential=True,
            )
        ]
        core = text[: cut.start()]
    t = " ".join(core.lower().strip(" ?.").split())
    t = re.sub(
        r"^(?:(?:could you|can you|kindly|please|i need you to|you should|now|would you kindly) )+",
        "",
        t,
    )
    t = re.sub(r"(?:, please| for me)$", "", t)
    t = re.sub(
        r"\b(objects|flowers|lamps|valves|circles) that are (red|blue)\b", r"\2 \1", t
    )
    t = re.sub(r"\b(\w+) \1\b", r"\1", t)
    t = " ".join(NUM.get(w, w) for w in t.split())
    m = re.fullmatch(r"(.+) should be (drawn|counted|converted|checked)", t)
    if m:
        t = (
            dict(drawn="draw", counted="count", converted="convert", checked="check")[
                m[2]
            ]
            + " "
            + m[1].removeprefix("the requirement ")
        )
    head, _, tail = t.partition(" ")
    verb = VERBS.get(head)
    options = []

    def put(op, obj, c, n=0, arg=""):
        options.append((op, stem(obj), c, int(n), arg))

    p = re.search(TAIL, tail)
    if lexical and p:
        put("count", p[2], p[1])
    elif verb == "convert":
        m = re.fullmatch(r"(\d{1,6}) (cm|m|min|s) to (cm|m|min|s)", tail)
        if m:
            options.append(("unit", "measurement", "", int(m[1]), m[2] + ":" + m[3]))
    elif verb == "check":
        m = re.fullmatch(r"for (no|exactly \d+|at least \d+|at most \d+) " + TAIL, tail)
        if m:
            key = m[1].split()[0] if not m[1].startswith("at ") else m[1].split()[1]
            put(
                dict(no="none", exactly="exact", least="lower", most="upper")[key],
                m[3],
                m[2],
                0 if key == "no" else m[1].split()[-1],
            )
    elif verb == "draw":
        m = re.fullmatch(r"(\d+) " + TAIL, tail)
        if m:
            put("artwork", m[3], m[2], m[1])
    elif verb == "count" and p:
        c, obj = p.groups()
        if p.start():
            if tail == obj + " except " + p[0]:
                put("except", obj, c)
        else:
            suffix = tail[p.end() :]
            if not suffix:
                put("count", obj, c)
            elif m := re.fullmatch(r" (left|right) of (it|marker zero)", suffix):
                for ref in "01" if m[2] == "it" else "0":
                    put(
                        "reference" if m[2] == "it" else "direction",
                        obj,
                        c,
                        arg=m[1] + ref,
                    )
            elif m := re.fullmatch(r" (before|after) marker zero", suffix):
                put("time", obj, c, arg=m[1] + "0")
            elif m := re.fullmatch(r" if there are at least (\d+) " + obj, suffix):
                put("condition", obj, c, m[1])
    if not options:
        residual = [
            dict(span=[0, len(text)], text=text, kind="unparsed", essential=True)
        ]
    return dict(
        source=text,
        explicit=[0, len(core)],
        options=options,
        residual=residual,
        permissions=[],
        defaults=["local preview"],
        inferred=[],
    )


def interpret(parsed, s, aided=True, gate="strict"):
    choices = parsed["options"]
    binding = "explicit"
    if aided and len(choices) > 1:
        choices = [c for c in choices if s["anchors"][int(c[4][-1])]["visible"]]
        binding = "context"
    out = dict(
        source=s["source"], binding=binding, decision="refuse", spec=None, value=None
    )
    if not choices:
        return out
    if len(choices) > 1 and gate == "strict":
        vals = [execute(compile_goal(c), s) for c in choices]
        out.update(
            decision="clarify",
            common=vals[0] if len(set(vals)) == 1 and not parsed["residual"] else None,
        )
        return out
    spec = choices[0]
    try:
        graph = compile_goal(spec)
        value = execute(graph, s)
    except (ValueError, KeyError, IndexError):
        out.update(decision="incompatible")
        return out
    out.update(
        spec=spec,
        graph=graph,
        value=value,
        decision="partial" if gate != "raw" and parsed["residual"] else "answer",
    )
    return out
