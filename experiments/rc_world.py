# SPDX-License-Identifier: MPL-2.0
"""Independent finite controls. No protected challenge texts."""

from random import Random
from collections import Counter
from rc_state import scope, instructions, timed
from rc_roles import parse

FAMILIES = ("correct", "exclude", "protect", "edit", "extra", "unclear", "filler")


def internal(f, t):
    v = "blue" if t == "red" else "red"
    return {
        "correct": f"{v}. Actually, {t}.",
        "exclude": f"Anything but {v}.",
        "protect": f"Select all {t} flowers and spare the {v} ones.",
        "edit": f"Paint them {t}, keep five flowers in a ring.",
        "extra": f"Choose glowing {t} petals.",
        "unclear": "I am not sure.",
        "filler": f"{t}, please.",
    }[f]


def matrix(seed):
    r = Random(seed)
    for j in range(32):
        target = r.choice(("red", "blue"))
        other = "red" if target == "blue" else "blue"
        rare = j % 2
        changed = (j // 2) % 2

        def token(x):
            if not rare:
                return x
            return (
                r.choice(("crimson", "vermilion", "rouge"))
                if x == "red"
                else r.choice(("azure", "navy", "cerulean"))
            )

        a, b = token(target), token(other)
        mode = "standalone" if j // 4 in (2, 3) else "reply"
        pairs = [
            (f"Not {b}.", f"{b} is the one to rule out."),
            (f"{b}. Actually {a}.", f"{a} supersedes my earlier {b}."),
            (f"Select {a} and spare {b}.", f"{b} stays untouched, pick {a}."),
            (
                f"Use {a}, keep five in a ring.",
                f"Keeping the circle of five, {a} it is.",
            ),
            (f"{a} please.", f"Well, {a} if you please."),
            (f"Pick the {a} valves.", f"For those valves I'd take {a}."),
            (f"Choose {a} petals.", f"Chose {a} petlas."),
            (f"Use {a} instead of {b}.", f"{b}? No, {a}."),
        ]
        yield rare, changed, pairs[j // 4][changed], mode, target


def inventory(seed):
    r = Random(seed)
    counts = Counter()
    for j in range(16):
        xs = [
            (r.choice(["red", "blue"]), r.choice([True, False])) for _ in range(j % 8)
        ]
        complete = j != 9
        if j == 10:
            xs[0] = (None, True)
        valid = complete and j != 10
        reds = [i for i, x in enumerate(xs) if x[0] == "red"]
        negatives = [i for i, x in enumerate(xs) if x[0] == "blue"]
        oracle = [
            negatives,
            reds,
            [i for i in reds if xs[i][1] == False],
            len(reds) < len(xs),
            len(reds) == 0,
            len(reds) < 4,
            len(xs) > 1,
            None,
        ]
        for op, y in zip(
            (
                "except red",
                "except nonred",
                "spare unless damaged",
                "not all red",
                "all nonred",
                "at most three",
                "all but two unchanged",
                "contradiction",
            ),
            oracle,
            strict=True,
        ):
            assert scope(op, xs, complete) == (y if valid else None)
        if valid and len(reds) == len(negatives) and reds != negatives:
            counts["same_count_wrong_set"] += 1
            altered = xs + [("red", True)]
            assert len(scope("except red", altered)) != len(
                scope("except nonred", altered)
            )
    return counts


def block(seed):
    c = inventory(seed)
    for rare, new, t, mode, target in matrix(seed):
        for expanded in (False, True):
            p = parse(t, mode, expanded)
            key = f"matrix{rare}{new}_{int(expanded)}"
            c[key + "_ok"] += p["target"] == target
            c[key + "_wrong"] += p["target"] not in (None, target)
    for axis in range(3):
        lines = instructions(seed, axis)
        rows = {}
        for full in Random(seed + axis).sample([True, False], 2):
            rows[full], ns = timed(lines, full)
            c["full" if full else "local"] += ns
        expected = [
            tuple(line.split()[-1] if k == axis else "red" for k in range(3))
            for line in lines
        ]
        assert rows[False] == rows[True] == expected
        c["typed"] += rows[False][-1] == expected[-1]
        # Flat state retains the last colour only. Fixed default attributes changes to preference.
        flat = ("red", "red", lines[-1].split()[-1])
        c["flat"] += flat == expected[-1]
    return c


def select(rows):
    def utility(i):
        hits = sum(v for r in rows for k, v in r.items() if k.endswith(f"_{i}_ok"))
        wrong = sum(v for r in rows for k, v in r.items() if k.endswith(f"_{i}_wrong"))
        return hits - 2 * wrong, hits + wrong

    return max((0, 1), key=utility)
