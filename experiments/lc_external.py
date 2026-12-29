# SPDX-License-Identifier: MPL-2.0
"""CLEVR historical adequacy test. Predictions frozen in L4A."""

from ling_external import sample, BASE, read, digest, encode, run, signature
from collections import Counter
import json


def study():
    rows = sample()
    bank = read(BASE / "ling/external/predictions", digest(encode(rows)))
    c = Counter()
    for i, (_, _, answer, program, scene) in enumerate(rows):
        c["all"] += 1
        outputs = []
        for name in ("linear", "expanded", "frozen"):
            plan = bank[name][i][0]
            if plan:
                try:
                    outputs.append((run(plan, scene), signature(plan)))
                except (ValueError, IndexError, KeyError):
                    continue
        if len(outputs) < 2:
            continue
        c["eligible"] += 1
        if all(y == outputs[0][0] for y, _ in outputs):
            c["agree"] += 1
            c["correct"] += outputs[0][0] == answer
            c["all_structural"] += all(s == signature(program) for _, s in outputs)
            c["none_structural"] += all(s != signature(program) for _, s in outputs)
    return c


if __name__ == "__main__":
    print(json.dumps(study(), indent=2))
