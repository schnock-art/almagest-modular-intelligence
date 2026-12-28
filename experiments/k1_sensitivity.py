"""Post-hoc label-cost and shift sensitivity. Final labels never enter selection."""

from k1_review import load
from k1_core import setup, sample, rng, apply, score, relative, fit
from k1_port import adapter, relative_head
from collections import defaultdict
from statistics import mean
import json, sys


def study(n):
    results = {}
    for domain, rows in load(n).items():
        stats = defaultdict(list)
        for row in rows:
            if not row["eligible"]:
                continue
            seed = row["seed"]
            a, b, x, y, u, v, p = setup(domain, seed)
            z = a(x)
            d = fit(z, y)
            q, truth = sample(domain, rng(seed, "final"), 256)
            r, lab = sample(domain, rng(seed, "validation"), 128)

            def accuracy(model, inputs, labels=truth):
                return score(apply(model, inputs)[:, 0], labels[:, 0])

            stats["local128_same_labels"].append(accuracy(fit(b(r), lab), b(q)))
            for k in (8, 16, 32, 64, 128, 256):
                ca, cb = a(p[:k]), b(p[:k])
                stats[f"ridge{k}"].append(
                    accuracy(d, apply(adapter(ca, cb, "ridge"), b(q)))
                )
                norm = fit(relative(z, ca), y, 0.1 * k / 64)
                stats[f"scaled_penalty{k}"].append(accuracy(norm, relative(b(q), cb)))
            ca, cb = a(p[:64]), b(p[:64])
            h = relative_head(z, y, ca)
            shifted, sy = sample(domain, rng(seed, "shift"), 256)
            shifted *= 2
            check, target = sample(domain, rng(seed, "fresh-shift-validation"), 128)
            check *= 2
            accept = accuracy(h, relative(b(check), cb), target) >= 0.85
            actual = accuracy(h, relative(b(shifted), cb), sy)
            assert actual == row["scores"]["shift"][0]
            stats["shift_local128"].append(
                accuracy(fit(b(check), target), b(shifted), sy)
            )
            stats["shift_ridge"].append(
                accuracy(d, apply(adapter(ca, cb, "ridge"), b(shifted)), sy)
            )
            stats["shift_accepted"].append(int(accept))
            stats["shift_wrong"].append(int(accept and actual < 0.85))
            # At equal labels, validate three pre-existing alternatives, choose by validation only.
            models = [(accuracy(h, relative(b(r), cb), lab), row["scores"]["k64"][0])]
            for kind in ("linear", "ridge"):
                models.append(
                    (
                        accuracy(d, apply(adapter(ca, cb, kind), b(r)), lab),
                        row["scores"][kind][0],
                    )
                )
            best = max(range(len(models)), key=lambda i: models[i][0])
            stats["validation_choice"].append(models[best][1])
            stats["chose_anchor"].append(int(best == 0))
            for name, log in row["requests"].items():
                count = log["stop"]
                k = 32 * (1 + (count - 8) // 4)
                stats[name + "_local"].append(accuracy(fit(b(u[:k]), v[:k]), b(q)))
            if "costs" in row:
                c = row["costs"]
                if row["state"] == "accepted" and row["scores"]["k64"][0] >= max(
                    0.85, row["scores"]["native"][0] - 0.05
                ):
                    for batches in (1, 2, 4, 16):
                        stats[f"ready_win_{batches}"].append(
                            int(
                                c["ready"] + batches * c["anchor"]
                                < c["setup_native"] + batches * c["native"]
                            )
                        )
        results[domain] = {k: [len(v), mean(v)] for k, v in stats.items()}
    return results


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("enable assertions")
    print(json.dumps(study(int(sys.argv[1])), indent=2))
