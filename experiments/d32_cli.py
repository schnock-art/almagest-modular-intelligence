"""Local research interface."""

import json, re
import d32_trial as t


def main(args):
    t.guard()
    if (
        not __debug__
        or len(args) > 2
        or not re.fullmatch("[1-9][0-9]{0,5}", args[1] if len(args) == 2 else "1")
    ):
        raise SystemExit(
            "Use development COMMAND [positive run number], assertions enabled"
        )
    op = args[0] if args else "schools"
    n = int(args[1]) if len(args) == 2 else 1
    if op == "run":
        return t.study(n)
    if op == "schools":
        print(
            "A Academy, W Wilderness, R Renaissance, X unrelated. Change probabilities per 32 transitions",
            t.SCHOOLS,
        )
        return
    if op == "review":
        from d32_review import review

        print(json.dumps(review(n), indent=2))
        return
    modes = {
        "compare": ["free", "forced"],
        "profile": ["history", "record"],
        "release": ["short", "reset", "own"],
        "transplant": ["keep", "counts", "full", "restore"],
        "trace": ["history", "free", "forced", "short", "counts", "restore"],
    }
    if op not in modes:
        raise SystemExit("Use schools, run, review, " + ", ".join(modes))
    x = t.read(t.path(n, 0), t.pin())["data"]["art"]
    if op == "trace":
        cal = t.read(t.path(n, "cal"), t.pin())["art"]
        assert t.encode(t.panel(0, "art", cal)) == t.encode(x)
    print(
        json.dumps(
            dict(
                initial=[0, 0, 0, None],
                domain="art",
                block=0,
                schools={k: {m: x[k][m] for m in modes[op]} for k in "AW"},
            ),
            indent=2,
        )
    )
