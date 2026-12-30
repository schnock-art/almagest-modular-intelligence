# SPDX-License-Identifier: MPL-2.0
"""Passive local demonstrations. No external effects."""

import json
from rc_roles import parse, baseline
from rc_trial import recover, sealed
from rc_gallery import gallery, parallel, GARDEN
from rc_state import history, membership, scope


def session(texts):
    if not 1 <= len(texts) <= 16:
        raise ValueError("one to sixteen turns")
    state = dict(count=5, layout="ring", colour="red")
    log = []
    for text in texts:
        p = parse(text)
        before = state.copy()
        if p["target"]:
            state["colour"] = p["target"]
        log.append(
            dict(
                original=text,
                interpretation=p,
                prior=before,
                current=state.copy(),
                superseded=before["colour"] if state != before else None,
                unresolved=p["unresolved"],
                permissions=[],
            )
        )
    return log


def corrected():
    lines = [
        "I now prefer red",
        "I now prefer blue",
        "I meant blue",
        "I observed blue",
        "I now prefer restore",
    ]
    log = history(lines, trace=True)
    assert log[-1]["active"]["account"] == ("blue", "blue", "red")
    return dict(
        initial="Keep five flowers in a ring.",
        roles=parse("Red. Actually, blue."),
        events=log,
        unrepresented=parse("Blue with gold outlines."),
        verified=log[-1]["active"]["account"],
    )


def dispatch(args):
    if not __debug__:
        raise ValueError("assertions required")
    op, *rest = args or ["correct"]
    if op in ("benchmark", "review", "replay"):
        (n,) = rest or ["1"]
        if op == "replay":
            from audit_rc import audit

            return audit(n)
        from rc_review import review

        return review(n, op == "benchmark")
    if op == "studio":
        return session(rest)
    if op in ("interpret", "request", "compare"):
        (text,) = rest
        frame = parse(text, "standalone" if op == "request" else "reply")
        if op == "compare":
            return dict(
                selected=frame,
                controls={
                    k: baseline(text, k) for k in ("last", "first", "frozen", "neg")
                },
            )
        return frame
    if rest:
        raise ValueError("unexpected argument")
    if op == "gallery":
        return gallery()
    if op == "roles":
        return [
            parse(t)
            for t in (
                "I previously selected red.",
                "Actually, blue instead of red.",
                "Did you select red?",
                "She suggested selecting red.",
                "I prefer blue next to red.",
            )
        ]
    if op == "exclude":
        p = parse("Select blue and protect red.", "standalone")
        return dict(
            frame=p,
            complete=membership(p, GARDEN, True),
            incomplete=membership(p, GARDEN, False),
            quantifiers={
                op: scope(op, [("blue", False), ("red", True)])
                for op in (
                    "not all red",
                    "all nonred",
                    "at most three",
                    "spare unless damaged",
                )
            },
        )
    if op == "correct":
        return corrected()
    if op == "supersede":
        return session(
            ["Red.", "Actually, blue.", "Maybe red.", "Blue instead of red."]
        )
    if op == "revise":
        return parallel()
    if op == "adequacy":
        return [
            parse(t)
            for t in ("Blue, please.", "Blue with gold outlines.", "Did you say red?")
        ]
    if op == "recover":
        return recover(sealed("recovery")[0], "adaptive", 3)
    raise ValueError("unknown L4C.1 operation")


def main(args):
    try:
        print(json.dumps(dispatch(args), indent=2))
    except (ValueError, OSError) as exc:
        raise SystemExit(str(exc))
