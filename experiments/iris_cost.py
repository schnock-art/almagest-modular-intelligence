# SPDX-License-Identifier: MPL-2.0
"""Development-only scaling controls. Independent of Study selection."""

import numpy as np
from iris_learn import Model, train
from iris_world import catalog, phrase, held


def extrapolate(scales, samples):
    # Rows are matched requests. Reserve last scale, bootstrap paired rows.
    values = np.asarray(samples, dtype=float).T
    rng = np.random.default_rng(34)
    idx = rng.integers(len(values), size=(500, len(values)))
    med = np.median(values, axis=0)
    draws = np.median(values[idx], axis=1)
    x = np.array(scales, dtype=float)
    x /= x[0]
    result = {}
    for name, basis in [
        ("linear", x),
        ("log", np.log(x)),
        ("sqrt", np.sqrt(x)),
        ("bounded", 1 - 1 / x),
    ]:
        design = np.column_stack((np.ones(len(x)), basis))
        weights = design[-1] @ np.linalg.pinv(design[:-1])
        errors = draws[:, :-1] @ weights - draws[:, -1]
        result[name] = dict(
            predicted_ns=float(med[:-1] @ weights),
            error_ns=float(med[:-1] @ weights - med[-1]),
            error_interval=np.percentile(errors, [2.5, 97.5]).tolist(),
        )
    return dict(medians_ns=med.tolist(), fits=result)


def study():
    widths = [128, 256, 512, 1024, 2048]
    queries = [
        (phrase(g, rev, f), g)
        for g in catalog(24)
        if not held(g)
        for rev in (False, True)
        for f in (0, 1)
    ]
    samples = []
    records = []
    for width in widths:
        w, meta = train(24, 51, width)
        m = Model(w, 24, 51)
        m.benchmark(queries[0][0])
        result = [m.benchmark(q) for q, _ in queries]
        samples.append([t[0] for _, t in result])
        records.append(
            dict(
                width=width,
                **meta,
                correct=sum(
                    g == expected for (g, _), (_, expected) in zip(result, queries)
                ),
                compact_bytes=m.compact.nbytes + m.map.nbytes,
                compact_median_ns=float(np.median([t[1] for _, t in result])),
            )
        )
    return dict(n=len(queries), profile=records, scaling=extrapolate(widths, samples))
