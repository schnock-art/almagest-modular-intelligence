# SPDX-License-Identifier: MPL-2.0
"""One bounded colour clarification, separate from the typed primary study."""

import json, re
from collections import Counter
from m314_store import ROOT, digest


def read_reply(text, last=False):
    t = text.lower().replace("?", "'")

    def explicit(s):
        return re.findall(r"\b(?:red|blue)\b", s)

    if last:
        words = explicit(t)
        return words[-1] if words else None
    if re.search(
        r"\b(either|both|neither|unsure|uncertain|maybe|perhaps|decline|pass|private|rather not|can't|cannot|don't know|not sure|skip|undecided|no preference|or)\b",
        t,
    ):
        return None
    tail = re.split(
        r"\b(actually|instead make it|correction|i mean|on second thought|changed my mind|scratch that|sorry|rather than that|make that|no|now)\b",
        t,
    )[-1]
    if not tail.strip(" .!"):
        tail = t
    tail = re.sub(r"\b(not|except|forget|ignore) (the )?(red|blue)\b", "", tail)
    found = set(explicit(tail))
    for shade, terms in (
        (
            "red",
            "warm|warmer|fire|scarlet|crimson|ruby|blood|cherry|tomato|strawberry|brick|first|former",
        ),
        ("blue", "cool|cooler|sky|ocean|sea|azure|sapphire|cobalt|second|latter"),
    ):
        if re.search(r"\b(" + terms + r")\b", tail):
            found.add(shade)
    return next(iter(found)) if len(found) == 1 else None


def study():
    data = (ROOT / "fixtures/l4c/lc-replies.json").read_bytes()
    assert digest(data) == (ROOT / "docs/l4c-replies.sha256").read_text().strip()
    rows = json.loads(data)
    assert len(rows) == 40 and set(Counter(x for x, _ in rows).values()) == {5}
    out = {}
    for method in ("last", "bounded"):
        counts = {}
        for label, t in rows:
            truth = None if label in ("unclear", "decline") else label.split("-")[-1]
            assert truth in (None, "red", "blue")
            v = read_reply(t, method == "last")
            for k in (label, "total"):
                c = counts.setdefault(k, Counter())
                c["resolved"] += v is not None and v == truth
                c["wrong"] += v is not None and v != truth
                c["abstain"] += v is None
                c["safe_hold"] += v is None and truth is None
        out[method] = counts
    return out


if __name__ == "__main__":
    print(json.dumps(study(), indent=2))
