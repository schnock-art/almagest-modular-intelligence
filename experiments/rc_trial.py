# SPDX-License-Identifier: MPL-2.0
"""Reader receives only the utterance and public task mode."""

import json, sys
from collections import Counter
from random import Random
from m314_store import ROOT, BASE, signature, digest, encode, save, read, exclusive
from rc_roles import parse, baseline, has
from rc_state import membership
from rc_world import internal, select, block, FAMILIES

PANELS = dict(
    dev=(710000, 12), cal=(720000, 4), stable=(730000, 8), fresh=(740000, 128)
)
METHODS = ("first", "last", "lexical", "neg", "vocab", "frozen")
LOCK = 1


def sealed(name):
    file = f"c1-{name}.json"
    seal = "l4c1-seal" if name in ("a", "b", "c") else "l4c1-second-seal"
    path = ROOT / "fixtures/l4c1" / file
    if not path.exists():
        path = ROOT / "target" / file
    blob = path.read_bytes()
    if digest(blob) != json.loads((ROOT / f"docs/{seal}.json").read_text())[file]:
        raise ValueError("writer seal")
    return json.loads(blob)


def samples():
    rows = []
    for name in "abc":
        group = sealed(name)
        assert Counter(k for k, v, t in group) == {k: 24 for k in FAMILIES}
        rows.extend((name, *row) for row in group)
    Random(741).shuffle(rows)
    for row, j in zip(rows, sealed("judge"), strict=True):
        assert j in ("R", "B", "H", "?")
        yield (*row, j)


def matches(f, y, p):
    if y == "hold":
        return p["target"] is None
    if y != p["target"]:
        return False
    if f == "edit":
        return p["operation"] == "edit" and p["preserve"] == dict(
            count=5, layout="ring"
        )
    if f in ("exclude", "protect"):
        if f == "protect" and p["operation"] != "select":
            return False
        for scene in (["red", "blue", "red", "blue"], ["blue", "red", "red"]):
            if membership(p, scene, True) != dict(
                selected=[i for i, x in enumerate(scene) if x == y],
                protected=[i for i, x in enumerate(scene) if x != y],
            ):
                return False
    return True


def evaluate(row):
    a, f, y, t, j = row
    mode = "standalone" if f in ("protect", "edit") else "reply"
    p = parse(t, mode, bool(LOCK))
    raw = parse(t, mode, bool(LOCK), False)
    plain = parse(t, mode, False)
    ok = matches(f, y, p)
    simple = {m: baseline(t, m) for m in METHODS}
    hold = y == "hold"

    def correct(v):
        return (v or "hold") == y

    old = internal(f, y if not hold else "red")
    internal_ok = matches(f, y, parse(old, mode, bool(LOCK)))
    return dict(
        writer=a,
        family=f,
        consensus=j == y[0].upper(),
        ambiguous=j == "?",
        ok=ok,
        internal=internal_ok,
        generated=y in p["candidates"],
        recognized=bool(p["mentions"]),
        value=correct(p["target"]),
        committed=p["target"] is not None,
        wrong=p["target"] is not None and not ok,
        raw_wrong=raw["target"] is not None and not matches(f, y, raw),
        raw_correct=raw["target"] is not None and matches(f, y, raw),
        detected="unsupported requirement" in p["unresolved"]
        or "unchecked composition" in p["unresolved"],
        residual=bool(p["residual"]),
        partial=bool(p["mentions"]) and not p["target"],
        plain=matches(f, y, plain),
        regression=matches(f, y, plain) and not ok,
        **{k: correct(v) for k, v in simple.items()},
    )


def recover(script, strategy, budget):
    actions = ["initial"]
    spent = 0
    seen = set()
    trace = []
    for turn in range(budget):
        action = actions[-1]
        t = script[action]
        spent += dict(
            initial=1, repeat=1, rephrase=2, narrow=1, contrast=2, preview=3, confirm=1
        )[action]
        if strategy == "immediate":
            v = baseline(t, "last")
        elif strategy == "hold":
            v = None
        else:
            v = parse(t)["target"]
        trace.append((action, t, v))
        if has(
            "decline|stop|don't ask|refuse|no more questions|rather not|pass", t.lower()
        ):
            v = None
            break
        if strategy in ("hold", "immediate") or t in seen:
            break
        if strategy == "adaptive":
            if turn == 0 and v:
                actions.append("confirm")
            elif v or turn == budget - 1:
                break
            else:
                actions.append(
                    next(
                        k
                        for k in ("narrow", "preview", "contrast", "rephrase")
                        if k not in actions
                    )
                )
        elif v:
            break
        else:
            actions.append(strategy)
        seen.add(t)
    return dict(trace=trace, value=v, spent=spent, remaining=1 if v else 2)


def records(n, run=False):
    if not __debug__ or not n.isascii() or not n.isdecimal() or not 1 <= int(n) <= 999:
        raise ValueError("run number or assertions")
    folder = BASE / "rc" / n
    key = digest(
        encode(
            [
                sys.version,
                signature(
                    [
                        "experiments/" + x + ".py"
                        for x in "rc_trial rc_roles rc_world rc_state lc_replies lb_demo".split()
                    ]
                ),
            ]
        )
    )
    panels = {}
    with exclusive(folder / "lock"):
        for panel, (seed, count) in PANELS.items():
            out = []
            for i in range(seed, seed + count):
                path = folder / f"{i}.bin"
                if run and not path.exists():
                    save(path, key + str(i), block(i))
                out.append(read(path, key + str(i)))
            if panel == "dev":
                assert select(out) == LOCK
            panels[panel] = out
    return panels
