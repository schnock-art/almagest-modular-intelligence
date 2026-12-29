# SPDX-License-Identifier: MPL-2.0
import json
from lc_language import interpret, Concept, Reading, modify, Grade
from lc_questions import plan, options, revise
from lc_preference import play
from lc_gallery import gallery, collaborate


def dialogue():
    gardens = [
        dict(flowers=["blue" if i % 2 else "red"] * 5, bed=i // 2) for i in range(8)
    ]

    def q(name, values, cost):
        return dict(
            name=name,
            values=values,
            cost=cost,
            reliability=1,
            direct=False,
            private=False,
        )

    world = dict(
        complete=True,
        goal=[len(g["flowers"]) for g in gardens],
        questions=[
            q("Which bed?", [g["bed"] for g in gardens], 2),
            q("Warm or cool petals?", [g["flowers"][0] == "blue" for g in gardens], 1),
        ],
        evidence=[],
    )
    ids, y, old = plan(world, "error", 0)
    assert y == 5 and old is None
    world["goal"] = [g["flowers"][0] for g in gardens]
    left, _, name = plan(world, "error", 0)
    assert ids == left
    survivors, value = revise(world, left, name, ("answer", True))
    assert survivors == [1, 3, 5, 7] and all(
        set(gardens[i]["flowers"]) == {value} for i in survivors
    )
    return dict(
        original="How many flowers in the same garden?",
        literal="count",
        evidence=gardens,
        alternatives=ids,
        common=y,
        missing="bed identity",
        later="What colour are they?",
        questions=options(world, ids, 0.05),
        selected=name,
        simulated_reply="cool",
        remaining=survivors,
        verified=value,
        permissions=[],
    )


def dispatch(args):
    if not __debug__:
        raise ValueError("assertions required")
    op, *rest = args or ["dialogue"]
    if op == "reply":
        from lc_replies import read_reply

        (text,) = rest
        value = read_reply(text)
        return dict(
            question="Which petals do you mean, red or blue?",
            original=text,
            provisional=value,
            unresolved=value is None,
            permissions=[],
        )
    if op == "collaborate":
        return collaborate(rest)
    if op in ("benchmark", "review", "replay"):
        (n,) = rest or ["1"]
        if op == "replay":
            from audit_lc import audit

            return audit(n)
        from lc_review import review

        return review(n, op == "benchmark")
    if rest:
        raise ValueError("unexpected argument")
    if op == "gallery":
        return gallery()
    if op == "intention":
        return [
            interpret(s)
            for s in (
                "Can you draw a circle?",
                "I wish I had a flower.",
                'She said "draw a tree".',
                "If only I could draw a flower.",
                "Draw a flower and export it.",
            )
        ]
    if op in ("clarify", "sufficient", "dialogue"):
        return dialogue()
    if op == "ambiguity":
        from lc_world import world, KINDS

        return {k: plan(world(660000, 6, k)[0], "error", 0) for k in KINDS}
    if op == "graded":
        out = {}
        for label, scale in (("flower", 10), ("garden", 1000), ("city", 1000000)):
            c = Concept("large", "width", "cm", label, scale, increasing=True)
            bounds = c.evaluate(Reading(8, 1, "cm", label, "ruler"))
            out[label] = [
                dict(
                    large=g.value,
                    very=modify(g, "very").value,
                    not_very=1 - modify(g, "very").value,
                )
                for g in bounds
            ]
        return dict(
            example_scales=out,
            unsupported=["natural looking", "fairly warm"],
            illustrative={
                w: modify(Grade(0.8), w).value
                for w in (
                    "slightly",
                    "somewhat",
                    "very",
                    "mostly",
                    "approximately",
                    "almost",
                )
            },
            permissions=[],
        )
    if op == "preference":
        return {
            k: play(660000, "informative", k)
            for k in ("stable", "develop", "change", "reject")
        }
    raise ValueError("unknown L4C mode")


def main(args):
    try:
        print(json.dumps(dispatch(args), indent=2))
    except (ValueError, OSError) as exc:
        raise SystemExit(str(exc))
