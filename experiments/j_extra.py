"""Exploratory physical validation of the registered margin rule."""

import json
from j_trial import key, path, guard, exclusive, save, read, deliver, measure
from j_garden import proposals, margin
from j_review import resources
from e42_local import Meter


def select(g):
    cs = list(proposals(g, 8))
    return deliver(g, max(cs, key=lambda c: margin(g, c)))


def run():
    guard()
    token = key()
    m = Meter()
    data = []
    try:
        for j in range(32):
            rows = read(path(1, j), token)["rows"]["data"]
            dest = path("margin1", j)
            with exclusive(dest.with_suffix(".lock")):
                if not dest.exists():
                    save(
                        dest,
                        token,
                        measure(m, lambda: [select(r["goal"]) for r in rows]),
                    )
                group = read(dest, token)
                for r, res in zip(rows, group["data"], strict=True):
                    i = r["forecast"]["choices"]["margin"]
                    if (
                        res["observation"] != r["outcomes"][i]
                        or res["sha"] != r["forecast"]["predictions"][i]["sha"]
                    ):
                        raise ValueError("disagreement")
                data.append(group)
    finally:
        m.close()
    print(
        json.dumps(
            dict(
                resources(data),
                wins=sum(a["observation"]["valid"] for x in data for a in x["data"]),
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    run()
