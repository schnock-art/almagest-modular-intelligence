# SPDX-License-Identifier: MPL-2.0
"""Opt-in research commands, separate from language interpret and ask."""

import json
from ling_cards import scope, paraphrase, pairs, diagnose, scene
from ling_parse import candidates, interpret
from ling_graph import TYPES
from ling_trial import records, catalogue
from ling_world import PANELS, FAMILIES


def dispatch(args):
    if not __debug__:
        raise ValueError("require assertions")
    op, *rest = args or ["capabilities"]
    if op == "blind":
        from ling_blind import blind

        return blind(rest)
    if op in ("benchmark", "review", "replay"):
        (n,) = rest or ["1"]
        if op == "replay":
            from audit_ling import audit

            return audit(n)
        from ling_review import review

        return review(n, op == "benchmark")
    if op == "panel":
        split, n, *name = rest
        if split not in PANELS or (
            name and (len(name) != 1 or name[0] not in FAMILIES)
        ):
            raise ValueError("panel or family")
        selected = [
            x
            for row in records(n, split, True)
            for x in row["items"]
            if not name or x["family"] == name[0]
        ]
        return dict(
            requests=len(selected),
            faithful=sum(x["scores"]["strict"]["faith"] for x in selected),
        )
    if op in ("diagnose", "interpret", "alternatives"):
        (text,) = rest or ["Count red flowers left of it."]
        if op != "alternatives":
            return diagnose(text)
        s = scene()
        p = candidates(text)
        return dict(
            parsed=p,
            evidence=s,
            without_binding=interpret(p, s, False),
            bound=interpret(p, s),
        )
    if rest:
        raise ValueError("unexpected arguments")
    if op == "scope":
        return scope()
    if op == "paraphrase":
        return paraphrase()
    if op == "counterfactual":
        return pairs()
    if op == "represent":
        return catalogue()
    if op == "capabilities":
        return dict(contract=TYPES, panels=PANELS, families=FAMILIES, authority=[])
    if op == "gallery":
        from ling_gallery import gallery

        return gallery()
    raise ValueError(
        "use language l4a capabilities|represent|interpret|alternatives|scope|paraphrase|counterfactual|diagnose|benchmark|review|replay|panel|blind|gallery"
    )


def main(args):
    try:
        print(json.dumps(dispatch(args), indent=2))
    except (ValueError, KeyError, OSError, EOFError) as exc:
        raise SystemExit(f"L4A refused: {exc}")
