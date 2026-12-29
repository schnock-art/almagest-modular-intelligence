# SPDX-License-Identifier: MPL-2.0
"""Guarded adapter for labelled collections. Leaves the frozen projection intact."""

from ling_parse import candidates, interpret


def guarded(text, s):
    p = candidates(text)

    def missing(reason):
        return dict(decision="missing", reason=reason, parsed=p, value=None)

    if not p["options"]:
        return missing("unresolved expression")
    op, noun, *_ = p["options"][0]
    if op not in ("unit", "artwork"):
        if s.get("complete") is not True:
            return missing("collection completeness")
        if noun != "objects":
            labels = s.get("kinds")
            if (
                not labels
                or len(labels) != len(s["objects"])
                or not all(type(k) == str and k for k in labels)
            ):
                return missing("category membership")
            indices = [i for i, k in enumerate(labels) if k == noun]
            s = dict(s, objects=[s["objects"][i] for i in indices])
            p["membership"] = indices
    return dict(parsed=p, **interpret(p, s))
