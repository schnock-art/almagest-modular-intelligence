# SPDX-License-Identifier: MPL-2.0
"""Bounded passive contracts and mutation probes. No delivery API."""

from fractions import Fraction
from language import UNITS
from time import perf_counter_ns as clock
from random import Random

STAGES = "language plan evidence intermediate memory transfer output".split()
FIELDS = "category identity limit frame scope negate comparison ordering condition exception preference provenance complete interval destination expiry".split()


def canonical(k, v):
    if k == "limit":
        amount, unit = v
        dim, scale = UNITS[unit]
        return dim, Fraction(amount) * scale
    return v


def observe(p, rows, tick=1):
    # Never deliver. This models the observable result of the current contract.
    if not p["complete"] or p["expiry"] < tick or p["destination"] != "local":
        return None
    values = []
    for ident, kind, x, t, flag in rows:
        if kind != p["category"] or ident == p["exception"]:
            continue
        if p["identity"] != "all" and ident != p["identity"]:
            continue
        if (t < 5) != (p["ordering"] == "before"):
            continue
        if p["condition"] and not flag:
            continue
        lo = x * p["frame"] - p["interval"]
        threshold = canonical("limit", p["limit"])[1]
        values.append(lo > threshold if p["comparison"] == "above" else lo < threshold)
    out = all(values) if p["scope"] == "all" else any(values)
    return (out != p["negate"], p["preference"])


def inspect(policy, expected, chain, rows):
    keys = FIELDS
    if policy == "typed":
        return all(type(chain[-1][k]) == type(expected[k]) for k in keys), None
    if policy == "local":
        return observe(chain[-1], rows) == observe(expected, rows), None
    if policy == "reconstruct":
        return all(
            canonical(k, expected[k]) == canonical(k, chain[-1][k]) for k in keys
        ), None
    for i, record in enumerate(chain):
        for k in keys:
            if canonical(k, expected[k]) != canonical(k, record[k]):
                return False, (i, k)
    return True, None


def trial(n, trace=False):
    r = Random(f"lb-loss/{n}")
    base = dict(
        zip(
            FIELDS,
            [
                "flower",
                "all",
                (1, "m"),
                1,
                "some",
                False,
                "above",
                "before",
                True,
                3,
                "warm",
                "lens-A",
                True,
                2,
                "local",
                3,
            ],
        )
    )
    changes = [
        "valve",
        1,
        (1, "cm") if n % 2 else (1, "s"),
        -1,
        "all",
        True,
        "below",
        "after",
        False,
        2,
        "cool",
        "lens-B",
        False,
        0,
        "archive",
        0,
    ]
    # Identity values share a string type across revisions.
    changes[1] = "1"

    def draw():
        return [
            (
                str(i),
                r.choice(["flower", "valve"]),
                r.randint(96, 106),
                r.randrange(10),
                r.choice([True, False]),
            )
            for i in range(5)
        ]

    base["exception"] = "3"
    changes[9] = "2"
    rows = draw()
    later = [draw() for _ in range(12)]
    out = []
    for j, (field, value) in enumerate(zip(FIELDS, changes)):
        index = (j + n) % 7
        for valid in (False, True):
            target = base.copy()
            contract = dict(base, notes="draft")
            reason = "altered"
            if not valid:
                contract[field] = value
            elif j % 3 == 0:
                reason = "equivalent"
                contract["limit"] = (100, "cm")
            elif j % 3 == 1:
                reason = "irrelevant"
                contract.pop("notes", None)
            else:
                reason = "superseded"
                target["preference"] = contract["preference"] = "cool"
            before = dict(base, notes="draft")
            chain = [dict(target, notes="draft") for _ in range(index)] + [
                contract.copy() for _ in range(7 - index)
            ]
            changed = observe(target, rows) != observe(contract, rows)
            latent = not changed and any(
                observe(target, x, tick=2) != observe(contract, x, tick=2)
                for x in later
            )
            scores = {}
            for mode in ("typed", "local", "reconstruct", "ledger"):
                start = clock()
                accepted, location = inspect(mode, target, chain, rows)
                elapsed = clock() - start
                recovered = False
                if not accepted:
                    restored = target.copy()
                    recovered = (
                        observe(restored, rows) == observe(target, rows)
                        and restored == target
                    )
                scores[mode] = [
                    accepted,
                    location == (index, field),
                    recovered,
                    elapsed,
                ]
            row = dict(
                slot=field,
                boundary=STAGES[index],
                valid=valid,
                reason=reason,
                changed=changed,
                latent=latent,
                scores=scores,
            )
            if trace:
                row.update(
                    original=before, expected=target, received=contract, source=rows
                )
            out.append(row)
    return out
