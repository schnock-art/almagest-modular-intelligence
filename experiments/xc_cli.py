# SPDX-License-Identifier: MPL-2.0
"""Local X1.1 controller. X1 gallery remains unchanged."""

from xc_trial import records, commission, run, matrix
from xc_review import calibration, aggregate
from xc_world import evidence, twins, groups
from m314_store import ROOT
import json


def command(op, rest):
    if not __debug__:
        raise SystemExit("enable assertions")
    if op in ("consolidate", "audit-choice", "choice-review"):
        (n,) = rest or ["2"]
        if op == "audit-choice":
            from audit_xc import audit

            return audit(n)
        execute = op == "consolidate"
        if execute:
            records(n, "smoke", True)
        dev = calibration(records(n, "development", execute))
        if dev != dict(
            fixed="teacher",
            simple="reliable",
            prediction=dict(changing="teaching", garden="observe", repeat="teaching"),
        ):
            raise ValueError(
                "development selection changed; use recorded reference environment"
            )
        if execute:
            records(n, "calibration", True)
        stable = records(n, "stable", execute)
        rows = records(n, "fresh", execute)
        if execute:
            return dict(stable=len(stable), fresh=len(rows), development=dev)
        return aggregate(rows, dev)
    if rest:
        raise SystemExit("unexpected arguments")
    if op == "beyond":
        from xc_gallery import gallery

        return gallery()
    if op in ("bottleneck", "optimise"):
        r = json.loads((ROOT / "docs/x11-results.json").read_text())
        return dict(
            prediction=r["development"]["prediction"],
            observed={
                k: v for k, v in r["totals"].items() if k.endswith(("_wall", "_useful"))
            },
            forecasts={k: r["forecast"][k] for k in ("F08", "F09", "F10")},
        )
    if op == "consult":
        return dict(twins=twins(11001), groups=groups(11001))
    if op == "blindspot":
        return evidence(11001)["hidden"]
    if op in ("alternatives", "choose"):
        return matrix(11001, 1)
    return dict(
        intention="locate the marked item",
        example=evidence(11001)["convention"],
        independent_report=run(commission(11001, 1), "local")[0],
    )
