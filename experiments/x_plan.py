# SPDX-License-Identifier: MPL-2.0
"""Finite typed search. No access to task generators or scoring."""

from time import perf_counter_ns as clock
from sk_class import teach
from sk_port import Host, factory, offer, local
from sk_demo import rosette, visible

PORTS = {
    "scale": ("samples", "calibrated"),
    "interval": ("calibrated", "bounds"),
    "flag": ("bounds", "indicators"),
    "study": ("bits", "rule"),
    "apply": ("rule", "indicators"),
    "report": ("indicators", "report"),
    "bloom": ("indicators", "garden"),
}
LANG = {
    "draw a garden": "garden",
    "make a garden": "garden",
    "write a report": "report",
    "make a report": "report",
}


def paths(goal, source, available, seen=()):
    if goal == source:
        yield ()
    elif goal not in seen:
        for op in available:
            a, b = PORTS[op]
            if b == goal:
                for prefix in paths(a, source, available, seen + (goal,)):
                    yield prefix + (op,)


def project(data, g, limit):
    return tuple(
        1 if g * (x - 1) > limit else 0 if g * (x + 1) <= limit else -1 for x in data
    )


def solve(v, channel, route=None, policy="goal", memory=None, styles=(0,)):
    start = clock()
    log = dict(
        view=vars(v),
        policy=policy,
        stages={},
        probes=0,
        lessons=[],
        authority=[],
        plans=[],
        questions=0,
    )

    def mark(stage):
        nonlocal start
        end = clock()
        log["stages"][stage] = log["stages"].get(stage, 0) + end - start
        start = end

    def stop(why, out=None):
        log["status"] = why
        return out, log

    goal = v.goal or LANG.get(v.words)
    mark("interpret")
    if v.unresolved or not goal:
        return stop("concept")
    if goal not in ("report", "garden"):
        return stop("impossible")
    log["authority"].append(v.allowed)
    if not v.allowed:
        return stop("authority")
    if not v.data:
        return stop("observation")
    if v.unit not in ("bits", "ms", "mm"):
        return stop("representation")
    source = "bits" if v.unit == "bits" else "samples"
    ops = v.ports
    mark("discover")
    plans = list(paths(goal, source, ops)) if route is None else [route]
    log["plans"] = plans
    if not plans:
        return stop("operation")
    plan = min(plans, key=len)
    log["selected"] = plan
    mark("plan")
    if len(plan) > v.budget:
        return stop("budget")
    current = source
    bits = None
    for op in plan:
        if op not in ops or PORTS[op][0] != current:
            return stop("composition")
        current = PORTS[op][1]
        if op == "scale":
            g = v.gains[0]
            variants = [project(v.data, x, v.limit) for x in v.gains]
            log["alternatives"] = variants
            if (
                len(v.gains) > 1
                and policy != "first"
                and (policy == "all" or len(set(variants)) > 1)
            ):
                if policy == "agree":
                    return stop("evidence")
                if v.probes < 1:
                    return stop("budget")
                g = channel.read()
                log["probes"] = 1
            log["gain"] = g
            calibrated = [(x * g, g) for x in v.data]
        elif op == "interval":
            bounds = [(x - d, x + d) for x, d in calibrated]
            log["bounds"] = bounds
        elif op == "flag":
            bits = tuple(
                int(a > v.limit) if a > v.limit or b <= v.limit else -1
                for a, b in bounds
            )
        elif op == "study":
            w = factory("Linden", 7)
            h = Host("studio")
            candidates = []
            if memory and "code" in memory:
                candidates.append(("retained", memory["code"]))
            candidates.extend(channel.offers)
            mark("memory")
            while True:
                if candidates:
                    who, code = candidates.pop(0)
                elif channel.learn:
                    code, pairs, calls, left = teach(
                        "student", channel.pool, channel.ask
                    )
                    log.update(questions=calls, pairs=pairs, remaining=left)
                    who = "local"
                    mark("teaching")
                else:
                    return stop("validation" if log["lessons"] else "procedure")
                p = offer(code, who)
                ok = local(w, h, p, channel.checks)
                log["lessons"].append((who, p.content, ok))
                mark("validation")
                if ok:
                    break
                if who == "local":
                    return stop("validation")
            if memory is not None:
                memory["code"] = code
            channel.authorise(w, h, p)
            mark("grant")
        elif op == "apply":
            bits = tuple(w.use(h, x) for x in v.data)
            if None in bits:
                return stop("authority")
        elif op == "report":
            out = tuple(enumerate(bits))
        elif op == "bloom":
            if -1 in bits:
                return stop("evidence")
            for style in styles:
                out = rosette(bits, style)
                mark("render")
                seen = visible(out)
                log.setdefault("readbacks", []).append((style, seen))
                mark("observe")
                if tuple(seen) == bits:
                    break
            else:
                return stop("verification")
        mark(op)
    if current != goal:
        return stop("composition")
    log["bits"] = bits
    permit = channel.release(v.destination, len(plan))
    log["authority"].append(permit)
    mark("release")
    return stop("delivered", out) if permit else stop("authority")
