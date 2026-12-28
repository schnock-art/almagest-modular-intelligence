"""Independent score calculation using residual coordinates and augmented least squares."""

from k1_core import np, sample, rng, setup, unit, relative, apply, encode
from k1_trial import trial
from k1_review import load
from k1_port import relative_head
import subprocess, sys, json


def code(e, x):
    d = (x[:, None, :] * e.mask - e.centers[None, :, :]) ** 2
    return np.exp(-d.mean(2) / 2) - e.offset


def normalize(x):
    return x / np.sqrt(np.einsum("ij,ij->i", x, x))[:, None]


def solve(x, y):
    d = x.shape[1]
    aug = np.column_stack((x, np.ones(len(x))))
    return np.linalg.lstsq(
        np.vstack((aug, np.sqrt(0.1) * np.eye(d, d + 1))),
        np.vstack((2.0 * y - 1, np.zeros((d, y.shape[1])))),
        rcond=None,
    )[0]


def predict(x, w):
    return np.column_stack((x, np.ones(len(x)))) @ w


def check(n):
    from a12 import exchange, program, BENCH

    data = load(n)
    worst = 0
    compact_errors = 0
    pairs = 0
    with subprocess.Popen(
        [BENCH], stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as worker:
        for domain, items in data.items():
            for stored in items:
                seed = stored["seed"]
                replay = trial(domain, seed)
                for row in (stored, replay):
                    row.pop("costs", None)
                assert encode(stored) == encode(replay)
                if not stored["eligible"]:
                    continue
                pairs += 1
                a, b, x, y, u, v, p = setup(domain, seed)
                q, l = sample(domain, rng(seed, "final"), 256)
                z = code(a, x)
                t = code(b, q)
                assert np.allclose(t, b(q), atol=1e-12, rtol=0)
                ac = code(a, p[:64])
                bc = code(b, p[:64])
                training = normalize(z) @ normalize(ac).T
                features = normalize(t) @ normalize(bc).T
                truth = exchange(
                    worker,
                    program(
                        [dict(anchors=[1, arr.tolist()]) for arr in (t[0], bc[0])],
                        ("cosine", 0, 1),
                    ),
                )["Ok"][0]["similarity"]
                assert abs(truth - features[0, 0]) < 1e-12
                w = solve(training, y)
                native = solve(z, y)
                aligned = (
                    np.column_stack((t, np.ones(len(t))))
                    @ np.linalg.lstsq(
                        np.column_stack((bc, np.ones(len(bc)))), ac, rcond=1e-10
                    )[0]
                )
                predictions = dict(
                    k64=predict(features, w),
                    raw=predict(t, native),
                    linear=predict(aligned, native),
                    native=predict(t, solve(code(b, u), v)),
                )
                for key, preds in predictions.items():
                    assert np.array_equal(
                        ((preds > 0) == l).mean(0), stored["scores"][key]
                    )
                model = relative_head(a(x), y, a(p[:64]))
                raw = apply(model, relative(b(q), b(p[:64])))
                compact = unit(b(q)) @ (unit(b(p[:64])).T @ model[0]) + model[1]
                compact_errors += int(((compact > 0) != (raw > 0)).sum())
                worst = max(worst, float(abs(raw - compact).max()))
                assert np.max(abs(raw - predictions["k64"])) < 1e-10
                for log in stored["requests"].values():
                    for k, r in enumerate(log["records"], 8):
                        assert len(set(r["indices"])) == len(r["indices"]) == k
                        if k > 8:
                            prev = log["records"][k - 9]
                            assert prev["indices"] + [prev["next"]] == r["indices"]
                assert stored["rollback"] and a.version() != b.version()
        worker.stdin.close()
        assert worker.wait() == 0
    return dict(
        pairs=pairs,
        compact_decisions=pairs * 512,
        compact_disagreement=compact_errors,
        max_error=worst,
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("enable assertions")
    print(json.dumps(check(int(sys.argv[1])), indent=2))
