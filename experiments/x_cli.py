# SPDX-License-Identifier: MPL-2.0
"""Research surface only. No external destinations or submitted programs."""

import json
from x_plan import PORTS
from x_trial import block, records, trial, run


def main(args):
    if not __debug__:
        raise SystemExit("require assertions")
    op, *rest = args or ["inspect"]
    if op in (
        "adequacy",
        "blindspot",
        "investigate",
        "alternatives",
        "choose",
        "bottleneck",
        "optimise",
        "consult",
        "beyond",
        "consolidate",
        "audit-choice",
        "choice-review",
    ):
        from xc_cli import command

        result = command(op, rest)
    elif op in ("benchmark", "review", "replay", "compare"):
        (n,) = rest or ["1"]
        if op == "benchmark":
            trial(0, "smoke")
        stable = records(n, "stable", op == "benchmark")
        rows = records(n, "fresh", op == "benchmark")
        if op == "benchmark":
            result = dict(stable=len(stable), fresh=len(rows))
        elif op == "replay":
            from audit_x import audit

            result = audit(n)
        else:
            from x_review import review

            result = review(rows, stable)
    elif rest:
        raise SystemExit("unexpected arguments")
    elif op == "capabilities":
        result = PORTS
    elif op == "gallery":
        from x_gallery import gallery

        result = gallery()
    elif op in ("inspect", "solve", "trace", "explain"):
        c = list(block(1, "show"))[-1]
        log, _ = run(c, "words")
        result = log if op != "inspect" else dict(ports=PORTS, request=log["view"])
    else:
        raise SystemExit(
            "use integrate capabilities|inspect|solve|trace|explain|gallery|benchmark|compare|review|replay"
        )
    print(json.dumps(result, indent=2))
