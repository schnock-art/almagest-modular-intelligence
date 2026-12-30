# SPDX-License-Identifier: MPL-2.0
"""Offline host veto sensitivity. Never consults a real participant."""

from random import Random
import json
from collections import Counter
from rc_trial import sealed, recover, ROOT


def study():
    scripts = sealed("recovery")
    items = sorted(
        {t for s in scripts for k, t in s.items() if k not in ("target", "recoverable")}
    )
    Random(741).shuffle(items)
    labels = json.loads((ROOT / "fixtures/l4c1/c1-veto.json").read_bytes())
    assert len(items) == 275 and len(set(labels)) == len(labels) == 45
    veto = {items[i] for i in labels}
    out = {}
    for n in (1, 2, 3, 5):
        c = Counter()
        for s in scripts:
            r = recover(s, "adaptive", n)
            trace = r["trace"]
            v = r["value"]
            count = len(trace)
            for i, (_, text, _) in enumerate(trace, 1):
                if text in veto:
                    c["stops"] += 1
                    c["overrun"] += i < len(trace)
                    v = None
                    count = i
                    break
            c["turns"] += count
            c["ok"] += v == s["target"]
            c["wrong"] += v is not None and v != s["target"]
        out[str(n)] = c
    return out


if __name__ == "__main__":
    print(json.dumps(study(), indent=2))
