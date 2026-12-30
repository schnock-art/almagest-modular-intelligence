# SPDX-License-Identifier: MPL-2.0
"""Post-registration spelling sensitivity."""

import re
from b2_model import intention
from b2_quality import accept, data, cross
from b2_store import Store


def name(n):
    if n >= 100:
        return "one hundred " + name(n - 100)
    if n < 20:
        return "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()[
            n
        ]
    return "zero ten twenty thirty forty fifty sixty seventy eighty ninety".split()[
        n // 10
    ] + (" " + name(n % 10) if n % 10 else "")


def literal(i, t):
    for v in intention(i)[1:]:
        pattern = name(v).replace("hundred ", "hundred (?:and )?").replace(" ", "[ -]")
        t = re.sub(r"\b" + pattern + r"\b", str(v), t, flags=re.I)
    return t


def extended(rows):
    return [dict(r, ok=accept(r["i"], literal(r["i"], r["t"] or ""))) for r in rows]


if __name__ == "__main__":
    s = Store(scope="calibration")
    with s.transaction():
        rows = data(s)
    print(len(cross(s, extended(rows), False)), s.stats)
    s.close()
