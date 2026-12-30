# SPDX-License-Identifier: MPL-2.0
"""Answer-blind classifier, independently versioned parse, score and analysis."""

import time, json
from b2_generate import Queue
from b2_model import spec
from b2_store import key, Store
from b2_tasks import checked


def solve(q, public, reference, draw=0, evaluator=1, parser=1, offline=False):
    prompt = (
        "Which operation is requested? A for addition or B for multiplication. Return just the JSON letter. Input: "
        + json.dumps(public, sort_keys=True)
    )
    req = spec(q.model, prompt, dict(type="string", enum=["A", "B"]), 992, draw)
    raw, r = q.request(req)

    def decode():
        try:
            ans = json.loads(r["response"])
            if r["done_reason"] == "stop" and ans in ["A", "B"]:
                return ans
        except (ValueError, TypeError):
            if (
                parser == 2
                and r["done_reason"] == "stop"
                and r["response"] in ("A", "B")
            ):
                return r["response"]
        return None

    parsed, code = q.s.get(
        "interpretation", dict(parser=parser), None if offline else decode, [raw]
    )
    policy = dict(
        evaluator=evaluator,
        reference=key(reference),
        evidence=key(public),
        metric=1,
        threshold=1,
        rubric="exact operation",
        equivalence="letter",
    )
    return q.s.get(
        "evaluation",
        policy,
        None
        if offline
        else lambda: dict(issued=code is not None, ok=code == reference),
        [parsed],
    )


def sample(j, changed):
    t = checked(17 * (500 + j), 0)
    if j % 2:
        t["public"]["text"] = f"Multiply {502 + j} by 2."
        t["intent"]["scope"] = "product"
        t["reference"] = (502 + j) * 2
    if changed and j in [7, 31]:
        t["public"]["evidence"] = {"note": "Use decimal notation."}
    return t


def run(s, n=40, changed=False, draw=0, ev=1, offline=False, stop=None, model="small"):
    start = time.perf_counter()
    cpu = time.process_time()
    before = s.stats.copy()
    outcomes = []
    ids = []
    with Queue(s, model, n, 300, offline) as q:
        for j in range(n):
            s.group(["world", 500 + j])
            rid, t = s.get(
                "trial",
                dict(index=j, rev=int(changed and j in (7, 31)), generator=1),
                None if offline else lambda: sample(j, changed),
            )
            ident, score = solve(
                q, t["public"], "B" if j % 2 else "A", draw, ev, offline=offline
            )
            ids.extend([rid, ident])
            outcomes.append(score)
            if j + 1 == stop:
                raise InterruptedError
        s.get(
            "run",
            dict(n=n, changed=changed, draw=draw, ev=ev, model=model),
            None if offline else lambda: dict(n=n),
            ids,
        )
    return dict(
        stats=dict(s.stats - before),
        seconds=time.perf_counter() - start,
        cpu=time.process_time() - cpu,
        hits=sum(x["ok"] for x in outcomes),
        issued=sum(x["issued"] for x in outcomes),
        signature=key(outcomes),
    )


def trial():
    s = Store(scope="regression")
    if s.db.execute("select count(*) from nodes where scope='regression'").fetchone()[
        0
    ]:
        raise RuntimeError("fresh scope required")
    r = {"fresh": run(s, draw="fresh")}
    a = time.perf_counter()
    try:
        run(s, stop=10)
    except InterruptedError:
        r["interrupted"] = dict(seconds=time.perf_counter() - a, stats=dict(s.stats))
    s.close()
    s = Store(scope="regression")
    r["resume"] = run(s)
    r["replay"] = [run(s, draw="fresh", offline=True) for _ in range(5)]
    r["rescore"] = run(s, ev=2)
    r["expand"] = run(s, n=44)
    r["selective"] = run(s, changed=True)
    r["full"] = run(s, changed=True, draw="independent")
    r["swap"] = run(s, model="large")
    s.close()
    return r


if __name__ == "__main__":
    from b2_model import library

    with (library() / "economic.json").open("x") as f:
        json.dump(trial(), f, indent=2)
