# SPDX-License-Identifier: MPL-2.0
"""Illustrative local policy checks. No external action or stored grant."""

from graphlib import TopologicalSorter
from lb_dialogue import dialogue, session, truth
from lb_cache import stream, service
from lb_identity import gardens, readings
from lb_follow import verify_members
from ling_bind import guarded


def restore(x, keep=None):
    if x is None:
        return dict(status="missing history")
    choices = dict(relative=x * 2, absolute=(x - 3) * 2)
    if keep is None and len(set(choices.values())) > 1:
        return dict(status="clarify", alternatives=choices)
    return dict(status="resolved", position=choices[keep or "relative"], permissions=[])


def affected(graph, changed):
    dirty = set(changed)
    if not dirty <= graph.keys() or any(set(v) - graph.keys() for v in graph.values()):
        raise ValueError("unknown source")
    for node in TopologicalSorter(graph).static_order():
        if dirty.intersection(graph[node]):
            dirty.add(node)
    return sorted(dirty)


class Local:
    def __init__(self):
        self.token = object()
        self.revoked = False

    def permits(self, token, scope, now, evidence):
        return (
            token is self.token
            and not self.revoked
            and scope == "preview"
            and 0 <= now < 2
            and evidence is True
        )


def revise():
    graph = dict(
        calibration=[],
        sensor=[],
        legend=[],
        level=["sensor", "calibration"],
        warning=["level"],
        caption=["warning", "legend"],
    )
    host = Local()
    log = []
    for tick, scale in enumerate((1, 2, None, 1)):
        dirty = affected(graph, ["calibration"])
        level = None if scale is None else scale * 6
        warning = None if level is None else level > 10
        log.append(
            dict(
                tick=tick,
                source=6,
                scale=scale,
                invalidated=dirty,
                reused=["sensor", "legend"],
                level=level,
                warning=warning,
                caption=None if warning is None else "high" if warning else "normal",
                preview=host.permits(host.token, "preview", tick, level is not None),
            )
        )
    return dict(graph=graph, revisions=log)


def context():
    initial, lines = dialogue(580000)
    out = session(initial, lines)
    history = out["history"]
    assert [h["state"] for h in history] == truth(initial)
    ref = history[11]["state"]["ref"]
    x = initial[ref][0]
    assert history[12]["state"]["plants"][ref][0] == restore(x, "relative")["position"]
    out.update(
        obligations=[
            dict(
                source=1,
                consumer=[2, 3, 4, 6],
                binding=history[1]["state"]["ref"],
                superseded_by=7,
            ),
            dict(source=7, consumer=[10, 11, 12, 13], binding=ref, superseded_by=15),
        ],
        undo=restore(x),
        resolved_by="relative operation retained",
        reused=["creation graph", "initial observation"],
        invalidated=[10, 11],
        recomputed=[11],
        verified_states=len(history),
    )
    return out


def binding():
    s = dict(
        objects=[("red", 0, 0), ("blue", 1, 0)],
        kinds=["valves", "flowers"],
        complete=True,
        source="local",
    )
    out = []
    for i in range(2):
        request = guarded("count red valves", s)
        receipt = request["parsed"]["membership"]
        out.append(
            dict(
                correct=request["value"],
                all_red=sum(x[0] == "red" for x in s["objects"]),
                members=receipt,
                verified=verify_members(s, receipt),
                mixed_allowed=verify_members(s, list(range(2))),
            )
        )
        s["objects"][1] = ("red", 1, 0)
    return out


def demo(op):
    if op == "context":
        return context()
    if op == "undo":
        return dict(
            ambiguous=restore(20),
            relative=restore(20, "relative"),
            absolute=restore(20, "absolute"),
            missing=restore(None),
        )
    if op == "revise":
        return revise()
    if op == "invalidate":
        return service(*stream(580000, 10), "selective", detail=True)
    if op == "reference":
        from lb_identity import trials

        return [
            dict(event=r["event"], candidates=r["choices"]["continuity"])
            for r in trials(580000)
        ]
    if op == "history":
        return gardens(580000)
    if op == "theseus":
        return readings(gardens(580000))
    if op == "conserve":
        from lb_conserve import trial

        return dict(contract=trial(580000, True)[0], binding=binding())
    if op == "removal":
        from lb_removal import case, CONDITIONS

        return {
            c: case("Prune unnecessary", "dependencies", False, True, False, True, c)
            for c in CONDITIONS
        }
    if op == "transfer":
        from lb_transfer import trial
        from lb_study import worker

        with worker() as w:
            return trial(580000, w)
    raise ValueError("unknown L4B example")
