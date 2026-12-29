# SPDX-License-Identifier: MPL-2.0
"""Public observations carry no persistent secret ID."""

from random import Random


def track(before, after, mode):
    if mode == "index":
        return [i for i, p in enumerate(after) if before[0] == p[0]]
    if mode == "description":
        return [i for i, p in enumerate(after) if p[1:3] == before[1:3]]
    if mode == "nearest":
        return [min(range(len(after)), key=lambda i: abs(after[i][2] - before[2]))]
    # An observed structural signature is allowed to persist only with a continuity certificate.
    if mode == "continuity":
        if any(p[-1] == "unknown" for p in after):
            return []
        return [
            i
            for i, p in enumerate(after)
            if p[3] == before[3] and p[-1] == "continuous"
        ]
    raise ValueError("policy")


def trials(n):
    r = Random(f"track/{n}")
    rows = []
    for event in (
        "recolour",
        "shorten",
        "swap",
        "move",
        "relabel",
        "occlude",
        "remove",
        "replace",
    ):
        old = [
            (i, (i % 2, 10 + i), 10 * i, r.sample(range(3, 90), 2), "continuous")
            for i in range(5)
        ]
        j = r.randrange(5)
        before = old[j]
        changed = [list(x) for x in old]
        if event == "recolour":
            changed[j][1] = (1 - before[1][0], before[1][1])
        if event == "shorten":
            changed[j][1] = (before[1][0], 1)
        if event == "swap":
            k = (j + 1) % 5
            changed[j][2], changed[k][2] = changed[k][2], changed[j][2]
        if event == "move":
            changed[j][2] += 19
        if event in ("remove", "occlude"):
            changed.pop(j)
        if event == "replace":
            for x in changed:
                x[-1] = "unknown"
        r.shuffle(changed)
        target = next((i for i, x in enumerate(changed) if x[0] == j), None)
        for i, p in enumerate(changed):
            p[0] = 100 + i
        result = {
            m: track(before, changed, m)
            for m in ("index", "description", "nearest", "continuity")
        }
        rows.append(
            dict(
                event=event,
                expected=None if event == "replace" else target,
                before=before,
                after=changed,
                choices=result,
            )
        )
    return rows


def gardens(n):
    r = Random(f"theseus/{n}")
    ids = r.sample(range(1000), 10)
    old = list(ids[:5])
    current = old.copy()
    states = []
    colors = ["red"] * 5

    def add(name, parts, project, parent, pattern, layout):
        states.append(
            dict(
                name=name,
                parts=list(parts),
                project=project,
                parent=parent,
                colors=list(pattern),
                layout=layout,
            )
        )

    add("original", current, "east", None, colors, "ring")
    for i in range(5):
        current[i] = ids[i + 5]
        colors[i] = "blue" if i % 2 == 0 else "red"
        add(
            "revision" + str(i + 1),
            current,
            "east",
            i,
            colors,
            "ring" if i != 2 else "row",
        )
    add("reassembly", old, "west", None, ["red"] * 5, "row")
    add("fork", current[::-1], "south", 4, ["gold"] * 5, "row")
    add("restored", old, "east", 5, ["red"] * 5, "ring")
    return states


QUESTIONS = (
    "the original garden",
    "the same garden",
    "the garden we were working on",
    "the garden with the original flowers",
    "the previous version",
    "the one that still satisfies the original requirements",
)


def readings(states):
    # Current live projects after replacement, before restoration. Historical versions remain addressable.
    original = states[0]
    live = [5, 6, 7]
    material = [i for i in live if set(states[i]["parts"]) == set(original["parts"])]
    project = [i for i in live if states[i]["project"] == original["project"]]
    structure = [i for i in live if states[i]["layout"] == original["layout"]]
    function = [i for i in live if len(states[i]["parts"]) == 5]
    history = [i for i in live if states[i]["parent"] is not None]
    visual = [i for i in live if states[i]["colors"] == original["colors"]]
    candidates = [
        [0],
        sorted(set(material + project + structure + history + visual)),
        project,
        material,
        [states[project[0]]["parent"]],
        function,
    ]
    return dict(
        conventions=dict(
            material=material,
            project=project,
            structure=structure,
            function=function,
            history=history,
            visual=visual,
        ),
        questions=[
            dict(
                text=q,
                alternatives=a,
                common_count=next(iter(v))
                if len(v := {len(states[i]["parts"]) for i in a}) == 1
                else None,
            )
            for q, a in zip(QUESTIONS, candidates)
        ],
    )
