# SPDX-License-Identifier: MPL-2.0
"""Exploratory scoped stops, selected-call accounting and model agreement."""

import json
from collections import Counter
from ld_infer import panel, paired, session, decode
from ld_port import LABELS, deterministic
from ld_host import Host
from rc_trial import sealed, recover
from rc_veto import study


def study_routes():
    b = session("1", "large")
    scopes = {}
    energy = {}
    for r in panel():
        t, f, y = r["text"], r["f"], r["y"]
        a = deterministic(f, t)
        if f == "control":
            scope = LABELS[f][y]
            c = scopes.setdefault(scope, Counter())
            c["total"] += 1
            c["exact"] += a == y
            c["stop"] += a is not None and a < 4
            if y < 4:
                h = Host()
                h.stop(a)
                ops = [
                    ("question", "drawing", "reuse"),
                    ("drawing",),
                    ("reuse",),
                    ("question",),
                ][y]
                c["scope_leak"] += any(h.can(op) for op in ops)
                h.stop(y)
                assert not any(h.can(op) for op in ops)
    for r in paired():
        t, f, i = r["text"], r["f"], r["id"]
        a = deterministic(f, t)
        g = b[i, "single"]
        for k, take in (
            ("fallback", a is None),
            ("adaptive", a is None or deterministic(f, t, "lexical") != a),
        ):
            if take:
                c = energy.setdefault(k, Counter())
                c["calls"] += 1
                c["package_j"] += g["pkg"]
                delta = g["samples"][-1][2] - g["samples"][0][2]
                assert delta >= 0
                c["device_j"] += delta / 1000
                c["cpu_s"] += g["cpu"]
                c["tokens"] += g["eval_count"]
                if f == "control":
                    c["control_hits"] += decode(g, f, "single")[0] == r["y"]
    scripts = sealed("recovery")
    return dict(
        scopes=scopes,
        energy=energy,
        historical=dict(
            n=len(scripts),
            before=sum(
                recover(s, "adaptive", 3)["value"] == s["target"] for s in scripts
            ),
            after=study()["3"],
        ),
    )


if __name__ == "__main__":
    print(json.dumps(study_routes(), indent=2))
