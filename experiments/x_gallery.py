# SPDX-License-Identifier: MPL-2.0
"""Fourteenth exhibition. Local passive previews, one injected indexing fault."""

import json
from time import perf_counter_ns as clock
from dataclasses import replace
from sk_demo import rosette, visible
from sk_class import execute, problem
from x_trial import ROOT, run, block
from x_world import referee
from i_study import send

DEST = ROOT / "docs/x-gallery"


def gallery(write=False):
    started = clock()
    c = list(block(1, "show"))[-1]
    mem = {}
    first, _ = run(c, "none")
    bad, _ = run(c, "fixed")
    assert first["status"] == "procedure" and bad["status"] == "validation"
    counter = [
        (x, y, execute(c.lesson[0], x))
        for x, y in c.checks
        if execute(c.lesson[0], x) != y
    ]
    log, art = run(c, "words", mem, (1,))
    assert log["success"] and counter
    bits = list(log["bits"])
    # Alternatives are previews under the same local commission. Simulate one offset.
    panels = dict(
        ivory=art, indigo=rosette(bits, 3), offset=rosette(bits[1:] + bits[:1], 2)
    )
    readings = {name: visible(blob) for name, blob in panels.items()}
    assert readings["offset"] != bits
    valid = [name for name in readings if readings[name] == bits]
    chosen = min(valid, key=lambda name: len(panels[name]))
    panels["final"] = panels[chosen]
    assert referee(c, panels["final"])
    _, ref, _, _, _, test = problem(8205001, "if")
    new = tuple(test[8:16])
    v = replace(c.view, data=new, words="make a garden")
    later = replace(c, view=v, truth=tuple(map(ref, new)))
    trace, panels["independent"] = run(later, "none", mem, (2,))
    assert trace["success"] and trace["lessons"][0][0] == "retained"
    readings["independent"] = visible(panels["independent"])
    history = dict(
        initial=first,
        rejection=bad,
        disagreements=counter,
        lesson=log,
        rule=mem["code"],
        candidate_bytes={k: len(b) for k, b in panels.items()},
        readings=readings,
        chosen=chosen,
        later=trace,
        elapsed_ns=clock() - started,
    )
    path = DEST / "history.json"
    if write:
        DEST.mkdir(exist_ok=True)
        for name, blob in panels.items():
            _, actual = send(["x1", name], blob)
            with (DEST / (name + ".svg")).open("xb") as stream:
                stream.write(actual)
        with path.open("x") as stream:
            json.dump(history, stream, indent=2)

    def stable(x):
        if isinstance(x, dict):
            return {
                k: stable(v)
                for k, v in x.items()
                if k not in ("elapsed_ns", "wall", "cpu", "stages")
            }
        return x

    if stable(json.loads(path.read_text())) != stable(json.loads(json.dumps(history))):
        raise ValueError("history")
    for name, b in panels.items():
        if (DEST / (name + ".svg")).read_bytes() != b:
            raise ValueError("changed gallery")
    return dict(chosen=chosen, counterexample=counter[0], later=readings["independent"])
