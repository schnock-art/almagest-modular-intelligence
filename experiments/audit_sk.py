"""Independent output checks, partition checks and deterministic replay."""

import json, sys
from sk_trial import records, block, problem, FAMILIES, execute, SPACE
from sk_population import populations
from sk_class import grammar


def audit(n):
    key, rows = records(n)
    tested = 0
    rules = 0
    copies = 0
    for i, row in enumerate(rows):
        other = block(i)
        for v in (row, other):
            v.pop("cost")
            for p in v["panel"].values():
                p.pop("ns")
            for m in v["school"].values():
                if isinstance(m, dict):
                    m.pop("ns")
        assert row == json.loads(json.dumps(other))
        f, ref, d, q, val, test = problem(row["seed"], FAMILIES[i // 24])
        assert sorted(d + q + val + test) == list(SPACE)
        assert all(execute(f, x) == ref(x) for x in SPACE)
        for mode in (
            "student",
            "contrast",
            "random",
            "positive",
            "correct",
            "adaptive",
            "independent",
            "diverse",
        ):
            item = row["school"][mode]
            assert len(set(x for x, y in item["pairs"])) == len(item["pairs"]) <= 16
            assert all(x in q and y == ref(x) for x, y in item["pairs"])
            # Directly filter the catalogue, without the intersection learner.
            v = next(
                v
                for v in grammar()[1]
                if all(((v >> x) & 1) == y for x, y in item["pairs"])
            )
            ok = all((v >> x) & 1 == ref(x) for x in val)
            right = sum((v >> x) & 1 == ref(x) for x in test)
            assert (
                right == item["research"][1]
                and ok == item["admitted"]
                and item["operational"] == ok * right
            )
            tested += 32
        for mode in ("copy", "student"):
            for pair in row["chains"][mode]:
                for child in pair:
                    assert all(execute(child["rule"], x) == ref(x) for x in SPACE)
                    copies += 1
        assert all(
            decision["destination"] == "local" and decision["remaining"] >= 0
            for decision in row["life"]["ledger"]
        )
        rules += 1
    popkey, data = populations(n)
    for r in data:
        assert len(r["rows"]) == 64 and r["source"][0] == 32
        for p in r["rows"]:
            for v in p.values():
                assert v[0] == 1 and v[1] == 32 and v[2] >= 16 and v[3] > 0
    return dict(
        key=key,
        population=popkey,
        teachers=rules,
        answers=tested,
        exact_descendant_tables=copies,
        paired_students=sum(len(r["rows"]) for r in data),
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("assertions required")
    print(json.dumps(audit(int(sys.argv[1]))))
