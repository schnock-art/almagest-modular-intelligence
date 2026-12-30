# SPDX-License-Identifier: MPL-2.0
"""Local CLEVR v1.0 controls. Only question strings enter the sealed bank."""

import json, subprocess, sys
from collections import Counter
import b1
from l22_graph import run, signature
from m314_store import BASE, ROOT, read, save, encode, digest, exclusive


def sample():
    b1.prepare("clevr")
    by = b1.groups("clevr", "val")
    old = set()
    for tier in ("regression", "milestone"):
        old.update(b1.choose("clevr", tier, b1.registry("clevr"), by, set())[0])
    for key, n in [
        (98410, 192),
        ("a4", 256),
        ("a41", 320),
        ("e42", 80),
        ("L12", 703),
        ("L21", 2048),
        ("L22", 768),
        ("K1", 256),
        ("L4A", 256),
    ]:
        old.update(
            sorted(
                by.keys() - old,
                key=lambda k: digest(
                    encode(["clevr", key, k] if key == 98410 else [key, k])
                ),
            )[:n]
        )
    assert len(old) == 5167

    def rank(k):
        return digest(encode(["L4D", k]))

    keys = sorted(by.keys() - old, key=rank)[:256]
    assert len(keys) == 256 and not set(keys) & old
    records = []
    for k in keys:
        s, q = min(by[k], key=lambda x: rank(x[1]["question_index"]))
        records.append(
            [
                k,
                q["question"],
                q["answer"],
                b1.plan(q["program"]),
                dict(
                    objects=s["objects"],
                    relationships=s["relationships"],
                    complete=True,
                    frame="observer",
                ),
            ]
        )
    return records


def study():
    folder = BASE / "ld" / "external"
    with exclusive(folder / "lock"):
        rows = sample()
        key = digest(encode(rows))
        path = folder / "predictions"
        if not path.exists():
            subprocess.run(
                [ROOT / "target/l2-env/Scripts/python.exe", __file__, "predict", key],
                input=encode([r[1] for r in rows]),
                check=True,
            )
        bank = read(path, key)
        scores = {}
        for name, preds in bank.items():
            c = Counter()
            for (_, _, y, program, scene), (prediction, _, ns) in zip(
                rows, preds, strict=True
            ):
                assert run(program, scene) == y
                for k in ["all"] + (["count"] if program[-1][0] == "count" else []):
                    c[k] += 1
                    c[k + "_ns"] += ns
                    if not prediction:
                        continue
                    c[k + "_generated"] += 1
                    try:
                        value = run(prediction, scene)
                        same = signature(program) == signature(prediction)
                    except (ValueError, KeyError, IndexError):
                        continue
                    c[k + "_answered"] += 1
                    c[k + "_structural"] += same
                    c[k + "_correct"] += value == y
            scores[name] = c
        return scores


if __name__ == "__main__":
    if sys.argv[1:2] == ["predict"]:
        from l22_trial import predictions

        save(
            BASE / "ld/external/predictions",
            sys.argv[2],
            predictions(json.load(sys.stdin)),
        )
    else:
        print(json.dumps(study(), indent=2))
