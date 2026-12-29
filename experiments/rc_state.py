# SPDX-License-Identifier: MPL-2.0
"""Versioned local revisions and finite set interpretations."""

from random import Random
from time import perf_counter_ns as clock
from lb_demo import affected

KINDS = ("belief", "binding", "preference")
CUES = {"I observed": "belief", "I meant": "binding", "I now prefer": "preference"}
GRAPH = {k: [] for k in KINDS} | {
    "calibration": ["belief"],
    "referent": ["binding"],
    "commission": ["preference"],
    "account": ["calibration", "referent", "commission"],
    "count": [],
    "layout": [],
}


def instructions(seed, axis, length=16, dense=False):
    r = Random(seed)
    lines = []
    for turn in range(length):
        colour = "blue" if turn == length - 1 else r.choice(["red", "blue"])
        keys = list(CUES) if dense else [list(CUES)[axis]]
        lines.append("; ".join(k + " " + colour for k in keys))
    return lines


def decode(line):
    changes = {}
    for clause in line.split("; "):
        prefix, _, value = clause.rpartition(" ")
        key = CUES.get(prefix)
        if (
            not key
            or value not in ("red", "blue", "retract", "restore")
            or key in changes
        ):
            return None
        changes[key] = value
    return changes


def history(lines, full=False, trace=False):
    initial = dict(
        belief="red", binding="red", preference="red", count=5, layout="ring"
    )
    current = initial.copy()
    prior = {k: [] for k in KINDS}
    log = []
    for j, line in enumerate(lines):
        if full:
            current = initial.copy()
            prior = {k: [] for k in KINDS}
        for text in lines[: j + 1] if full else [line]:
            patch = decode(text)
            if not patch:
                raise ValueError("unclassified revision")
            dirty = affected(GRAPH, patch)
            for k, v in patch.items():
                old = current[k]
                if v == "restore":
                    if not prior[k]:
                        raise ValueError("no history")
                    v = prior[k][-1]
                prior[k].append(old)
                current[k] = None if v == "retract" else v
            for child, key in zip(("calibration", "referent", "commission"), KINDS):
                if child in dirty:
                    current[child] = current[key]
            current["account"] = tuple(current[k] for k in KINDS)
        log.append(
            dict(
                turn=j,
                original=line,
                patch=patch,
                active=current.copy(),
                invalidated=dirty,
                prior={k: list(v) for k, v in prior.items()},
                permissions=[],
            )
            if trace
            else current["account"]
        )
    return log


def timed(lines, full):
    t = clock()
    states = history(lines, full)
    return states, clock() - t


def membership(frame, objects, complete):
    if (
        not complete
        or any(x not in ("red", "blue") for x in objects)
        or frame["target"] is None
    ):
        return None
    return dict(
        selected=[i for i, x in enumerate(objects) if x == frame["target"]],
        protected=[i for i, x in enumerate(objects) if x in frame["protected"]],
    )


def scope(op, objects, complete=True):
    if not complete or any(
        c not in ("red", "blue") or type(d) != bool for c, d in objects
    ):
        return None
    red = {i for i, (c, _) in enumerate(objects) if c == "red"}
    all_ids = set(range(len(objects)))
    other = all_ids - red
    return {
        "except red": sorted(other),
        "except nonred": sorted(all_ids - other),
        "spare unless damaged": sorted(i for i in red if not objects[i][1]),
        "not all red": bool(other),
        "all nonred": not red,
        "at most three": len(red) <= 3,
        "all but two unchanged": len(objects) >= 2,
        "contradiction": None,
    }[op]
