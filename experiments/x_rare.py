# SPDX-License-Identifier: MPL-2.0
"""Exploratory representable alternative. Rare on a skewed deployment population."""

import json
from random import Random
from sk_class import problem, execute, grammar
from sk_trial import flip


def study():
    vocab = set(grammar()[1])
    misses = [0, 0]
    for i in range(64):
        code, ref, *_ = problem(9100000 + i, "gate")
        draft = flip(code)
        r = Random(f"exposure/{i}")

        def table(c):
            return sum(execute(c, x) << x for x in range(128))

        assert table(code) in vocab and table(draft) in vocab
        discord = [x for x in range(128) if execute(draft, x) != ref(x)]
        same = [x for x in range(128) if x not in discord]
        # 256 independent positions, eight different disagreement states.
        deployment = r.sample(discord, 8) + r.choices(same, k=248)
        r.shuffle(deployment)
        order = list(range(256))
        r.shuffle(order)
        targeted = sorted(
            order,
            key=lambda j: execute(code, deployment[j]) == execute(draft, deployment[j]),
        )
        for j, indices in enumerate((order, targeted)):
            misses[j] += int(
                all(
                    execute(draft, deployment[k]) == ref(deployment[k])
                    for k in indices[:8]
                )
            )
    return dict(blocks=64, random=misses[0], challenged=misses[1])


if __name__ == "__main__":
    print(json.dumps(study()))
