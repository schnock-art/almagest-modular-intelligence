# SPDX-License-Identifier: MPL-2.0
"""A bounded edit language. Active references are distinct from descriptive predicates."""

from random import Random
from copy import deepcopy
from ling_parse import candidates
from ling_graph import compile_goal

RULES = {
    "Select the tallest flower": "select",
    "Choose the highest bloom": "select",
    "Make it blue": "blue",
    "Paint it blue": "blue",
    "Shorten it below the others": "short",
    "Move it left": "left",
    "A little farther left": "left",
    "Make the others taller": "grow",
    "Return it to its original position": "home",
    "Make the tallest one gold": "gold",
    "Switch to the other plot": "switch",
    "Return to our garden": "back",
    "Double its horizontal position": "double",
    "Undo the last move but preserve the doubling": "undo",
    "Undo everything except the colour changes": "colours",
    "Restore the original garden": "restore",
    "Make it red instead": "red",
}


def dialogue(n):
    r = Random("garden" + str(n))
    heights = r.sample(range(10, 30), 5)
    initial = [[20 + 10 * i, h, "red"] for i, h in enumerate(heights)]
    lines = [
        "Draw five red flowers.",
        "Choose the highest bloom" if n >= 540000 else "Select the tallest flower",
        r.choice(["Make it blue", "Paint it blue"]),
        "Shorten it below the others",
        "Move it left",
        "Make the others taller",
        "Return it to its original position",
        "Make the tallest one gold",
        "Switch to the other plot",
        "Return to our garden",
        "Move it left",
        "Double its horizontal position",
        "Undo the last move but preserve the doubling",
        "A little farther left",
        "Undo everything except the colour changes",
        "Restore the original garden",
    ]
    return initial, lines


def apply(state, op, initial):
    plants = state["plants"]
    ref = state["ref"]
    if op in ("select", "gold"):
        tallest = max(p[1] for p in plants)
        ids = [i for i, p in enumerate(plants) if p[1] == tallest]
        if len(ids) != 1:
            raise ValueError("ambiguous")
        ref = state["ref"] = ids[0]
    if op in ("switch", "back"):
        state["plot"] = "other" if op == "switch" else "garden"
    elif op == "restore":
        state.update(plants=deepcopy(initial), ref=None)
    elif op == "colours":
        for i, p in enumerate(plants):
            p[:2] = initial[i][:2]
    elif ref is None or state["plot"] != "garden":
        raise ValueError("missing referent")
    elif op in ("gold", "red", "blue"):
        plants[ref][2] = op
    elif op == "short":
        plants[ref][1] = min(p[1] for p in plants) - 1
    elif op == "left":
        plants[ref][0] -= 3
    elif op == "home":
        plants[ref][0] = initial[ref][0]
    elif op == "double":
        plants[ref][0] *= 2
    elif op == "grow":
        for j, p in enumerate(plants):
            if j != ref:
                p[1] += 2
    elif op != "select":
        raise ValueError("unsupported")


def session(initial, lines, mode="replay"):
    state = dict(plants=deepcopy(initial), ref=None, plot="garden")
    actions = []
    history = []
    graph = compile_goal(candidates(lines[0])["options"][0])
    if graph["nodes"][-1]["op"] != "draw":
        raise ValueError("creation")

    def rebuild():
        new = dict(plants=deepcopy(initial), ref=None, plot="garden")
        for action in actions:
            apply(new, action, initial)
        return new

    for i, text in enumerate(lines):
        if i:
            op = RULES[text]
            if op == "undo":
                if actions[-2:] != ["left", "double"]:
                    raise ValueError("missing dependency")
                actions.pop(-2)
                if mode == "inverse":
                    state["plants"][state["ref"]][0] += 3
                elif mode == "snapshot":
                    state = deepcopy(history[-3]["state"])
                else:
                    state = rebuild()
            else:
                actions.append(op)
                if mode == "fresh":
                    state = rebuild()
                else:
                    apply(state, op, initial)
        history.append(
            dict(
                request=text,
                state=deepcopy(state),
                retained_log=list(actions),
                active={
                    "colour": [p[2] for p in state["plants"]],
                    "position": [p[0] for p in state["plants"]],
                    "height": [p[1] for p in state["plants"]],
                },
                superseded={
                    "undo": ["left"],
                    "colours": ["geometry edits"],
                    "restore": ["all edits"],
                }.get(RULES.get(text), []),
                permissions=[],
            )
        )
    return dict(graph=graph, history=history)


def truth(initial):
    # Closed form, no command table or mutable editor.
    order = sorted(range(5), key=lambda j: -initial[j][1])
    first, second = order[:2]
    rows = []
    for i in range(16):
        ps = deepcopy(initial)
        if 2 <= i < 15:
            ps[first][2] = "blue"
        if 3 <= i < 14:
            ps[first][1] = min(x[1] for x in initial) - 1
        if i in (4, 5):
            ps[first][0] -= 3
        if 5 <= i < 14:
            for j in order[1:]:
                ps[j][1] += 2
        if 7 <= i < 15:
            ps[second][2] = "gold"
        if 10 <= i <= 13:
            x = initial[second][0]
            ps[second][0] = [x - 3, 2 * (x - 3), 2 * x, 2 * x - 3][i - 10]
        rows.append(
            dict(
                plants=ps,
                ref=None if i in (0, 15) else first if i < 7 else second,
                plot="other" if i == 8 else "garden",
            )
        )
    return rows


def trial(n):
    initial, lines = dialogue(n)
    reference = truth(initial)
    return {
        m: [
            int(h["state"] == expected)
            for h, expected in zip(session(initial, lines, m)["history"], reference)
        ]
        for m in ("fresh", "inverse", "snapshot", "replay")
    }


def bindings(n):
    initial, lines = dialogue(n)
    state = session(initial, lines)["history"]
    target = truth(initial)
    out = []
    for i in (2, 3, 4, 6, 10, 11, 13):
        isolated = dict(plants=deepcopy(initial), ref=None, plot="garden")
        try:
            apply(isolated, RULES[lines[i]], initial)
        except ValueError:
            pass
        out.append([target[i]["ref"], state[i]["state"]["ref"], isolated["ref"]])
    return out
