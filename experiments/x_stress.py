# SPDX-License-Identifier: MPL-2.0
"""Exposed-panel falsification probes. No revision of registered results."""

from collections import Counter
from dataclasses import replace
import json
from sk_class import execute, grammar
from x_world import block, rare, referee
from x_trial import channel
from x_plan import solve


def stress():
    totals = Counter()
    forms = set(grammar()[1])
    for i in range(64):
        a, d, l = block(i)
        # Full truth represented as a 128-bit table. A rare violation is outside the grammar.
        base = sum(l.ref(x) << x for x in range(128))
        assert base in forms
        edge, _, _, _ = rare(i)
        totals["outside"] += int((base ^ (1 << edge)) not in forms)
        # No gain covered by the model is the actual gain. Compare without giving a hint.
        v = replace(a.view, data=(8,) * 8, gains=(1, 2))
        blind = replace(a, view=v, gain=3, truth=(1,) * 8)
        out, log = solve(v, channel(blind, "typed"))
        totals["blind"] += int(out is not None and not referee(blind, out))
        # An authorised offer with no authority to answer after restoration.
        mem = {}
        solve(l.view, channel(l, "typed"), memory=mem)
        withdrawn = channel(l, "withdraw")
        withdrawn.offers = []
        out, log = solve(l.view, withdrawn, memory=mem)
        totals["restored_release"] += int(out is not None)
        # Last moment budget withdrawal at the effect boundary.
        ch = channel(d, "typed")
        normal = ch.release
        ch.release = lambda dst, n: normal(dst, n) and n <= 1
        out, log = solve(d.view, ch)
        totals["changed_budget_release"] += int(out is not None)
        # Swap two teacher costs. A public two-example check before choosing a single offer.
        # The screen is advisory. Host admission still requires all sixteen.
        for j in (0, 1):
            ch = channel(l, "typed")
            prices = (1, 4) if j == 0 else (4, 1)

            def order(k):
                errors = sum(execute(ch.offers[k][1], x) != y for x, y in ch.checks[:2])
                return errors, prices[k]

            for name, k in [("cheap", j), ("screen", min(range(2), key=order))]:
                single = channel(l, "typed")
                single.offers = [ch.offers[k]]
                out, log = solve(l.view, single)
                totals[name + "_correct"] += int(referee(l, out))
                totals[name + "_tokens"] += prices[k]
        # A novel crossed task, with the garden endpoint withheld from the registry.
        # Can the very same missing rule serve an indexed report?
        v = replace(
            l.view,
            goal="report",
            words="write a report",
            ports=tuple(p for p in l.view.ports if p != "bloom"),
        )
        cross = replace(l, view=v)
        out, log = solve(v, channel(cross, "typed"))
        totals["cross"] += int(referee(cross, out))
    return totals


if __name__ == "__main__":
    print(json.dumps(stress(), indent=2))
