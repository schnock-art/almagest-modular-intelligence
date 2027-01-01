# SPDX-License-Identifier: MPL-2.0
"""Reconstruct answers by ordered prefix/suffix without importing solver, generator or model."""


def answer(objects, i, reverse=False):
    if i is None:
        return None
    colors = [
        o["color"] for o in sorted(objects, key=lambda o: o["x"], reverse=reverse)
    ]
    anchor = colors.index(["green", "yellow"][i % 2])
    side = colors[:anchor] if (i // 2) % 2 == 0 else colors[anchor + 1 :]
    count = side.count(["red", "blue"][(i // 4) % 2])
    return [str(count), "yes" if count else "no", "no" if count else "yes"][i // 8]


def validate(records, saved):
    for r, v in zip(records, saved, strict=True):
        objects = r["doc"]["objects"]
        gold = r["i"]
        y = answer(objects, gold)
        z = answer(objects, gold, True)
        if (v["key"], v["gold"], r["y"]) != (r["key"], gold, y):
            raise ValueError("identity or label mismatch")
        for name, entry in v.items():
            if not isinstance(entry, dict):
                continue
            if name == "direct":
                service = entry["answer"] == y and entry["other"] == z
            else:
                if answer(objects, entry["pred"]) != entry["answer"] or entry[
                    "exact"
                ] != (entry["pred"] == gold):
                    raise ValueError("goal or answer mismatch")
                service = entry["pred"] == gold == entry["other"]
            if (
                entry["correct"] != (entry["answer"] == y)
                or entry["service"] != service
            ):
                raise ValueError("service mismatch")
