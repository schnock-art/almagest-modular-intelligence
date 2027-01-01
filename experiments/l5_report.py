# SPDX-License-Identifier: MPL-2.0
"""Offline reduction. Resample paired frames and seeds, never individual phrases."""

import numpy as np


def mean(xs):
    return 100 * float(np.mean(xs)) if xs else None


def reduce_runs(runs):
    fresh = [r for run in runs for r in run if r["panel"] == "fresh"]
    rows = [r for run in runs for r in run if r["panel"] != "fresh"]

    def rate(a, key="exact", data=rows):
        return mean([r[a][key] for r in data])

    def contrast(r):
        return [
            r["typed"]["exact"],
            r["native"]["exact"],
            r["bridge"]["exact"],
            r["repeat"]["exact"],
            r["large"]["exact"],
            r["small"]["exact"],
            r["typo"],
            r["typed"]["service"] - r["direct"]["service"] if r["count"] else 0,
        ]

    def effects(v):
        a, b, c, d, e, f, g, h = np.moveaxis(v, -1, 0)
        return (
            np.stack([a, a - np.maximum(b, c), a - d, e - f, h * 3, a - g], axis=-1)
            * 100
        )

    frames = sorted(set(r["family"] for r in rows))
    x = np.array(
        [
            [
                np.mean(
                    [
                        contrast(r)
                        for r in run
                        if r["panel"] != "fresh" and r["family"] == f
                    ],
                    axis=0,
                )
                for f in frames
            ]
            for run in runs
        ]
    )
    rng = np.random.default_rng(32)
    samples = x[
        rng.integers(len(runs), size=(2000, len(runs), 1)),
        rng.integers(len(frames), size=(2000, 1, len(frames))),
    ].mean(axis=(1, 2))
    keys = "F02 F03 F04 F05 F06 F08".split()
    times = np.array([r["typed"]["t"] for r in rows]) / 1e6
    lat = times.sum(axis=1)
    result = dict(zip(keys, effects(x.mean(axis=(0, 1))).tolist()))
    result.update(
        F01=rate("typed", data=fresh),
        F07=mean([r["rescue"] for r in rows if not r["typed"]["service"]]),
        F09=mean([v for r in rows for v in r["unsafe"]]),
        F10=mean([not r["typed"]["service"] for r in rows if r["typed"]["correct"]]),
        F11=float(np.median(lat)),
        F12=None,
    )
    arms = {}
    for arm in [
        "mode",
        "native",
        "bridge",
        "repeat",
        "small",
        "large",
        "typed",
        "direct",
        *(["wide"] if "wide" in rows[0] else []),
    ]:
        arms[arm] = {
            k: rate(arm, k)
            for k in (
                ["correct", "service"]
                if arm == "direct"
                else ["exact", "coverage", "correct", "service"]
            )
        }
        if arm != "direct":
            arms[arm]["slots"] = np.mean(
                [r[arm]["slots"] for r in rows], axis=0
            ).tolist()
            arms[arm]["service_ms"] = (
                float(np.median([r[arm]["pair_ns"] for r in rows])) / 1e6
            )
        else:
            arms[arm]["inference_ms"] = (
                float(np.median([sum(r[arm]["t"]) for r in rows])) / 1e6
            )
        if arm in ("small", "large", "wide", "typed"):
            metrics = arms[arm]
            metrics["inference_ms"] = (
                float(np.median([sum(r[arm]["t"]) for r in rows])) / 1e6
            )
            metrics["passes"] = (
                min(metrics["exact"], metrics["service"]) >= 90
                and metrics["coverage"] >= 95
                and metrics["inference_ms"] <= 10
                and not any(any(r[arm]["guards"]) for r in rows)
            )
    return dict(
        minimum_parameters=next(
            (
                n
                for a, n in [("small", 9816), ("large", 98304), ("wide", 983040)]
                if a in arms and arms[a]["passes"]
            ),
            None,
        ),
        measurements=result,
        intervals=dict(
            zip(keys, np.percentile(effects(samples), [2.5, 97.5], axis=0).T.tolist())
        ),
        arms=arms,
        held=len(rows),
        fresh=len(fresh),
        failures=sum(not r["typed"]["service"] for r in rows),
        apparent=sum(r["typed"]["correct"] for r in rows),
        family=x.mean(axis=0)[:, 0].tolist(),
        median_stages_ms=np.median(times, axis=0).tolist(),
        p95_ms=float(np.percentile(lat, 95)),
        serial_per_s=1000 / float(lat.mean()),
    )
