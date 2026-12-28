"""Explicit revision chains. Instructions cannot mutate a previously delivered file."""

from dataclasses import replace, asdict, dataclass
from f34_text import parse, witness
from f34_art import build, valid, paint, features, grade, observe, accepts
from f34_reference import judge
from i_studio import raster
from m314_store import digest, encode
from i_study import send


def interpretation(text):
    z = parse(text)
    return {**z, "goals": [g.record() for g in z["goals"]]}


@dataclass(frozen=True)
class State:
    goal: object
    parts: tuple
    locked: tuple = ()


def revise(state, line, first):
    g = state.goal
    ps = list(state.parts)
    locked = state.locked
    t = line.lower().rstrip(".! ")
    if t == "restore the original":
        return first
    if t == "keep everything else unchanged":
        return state
    if t in (
        "keep the tallest flower unchanged",
        "move the tallest flower slightly to the left",
        "move the original tallest flower slightly to the left",
    ):
        ref = first.parts if "original" in t else ps
        j = min(range(len(ref)), key=lambda i: ref[i].y)
        if g.kind != "flowers" or sum(abs(p.y - ref[j].y) < 1e-6 for p in ref) > 1:
            raise ValueError("ambiguous tallest")
        if t.startswith("keep"):
            return replace(state, locked=tuple(sorted(set(locked) | {j})))
        ps[j] = replace(ps[j], x=ps[j].x - 5)
    elif t in (
        "make the flowers warmer",
        "make the flowers cool",
        "make the flowers warm",
    ):
        if g.kind != "flowers":
            raise ValueError("missing flowers")
        warm = "cool" not in t
        if t.endswith("warmer") and all(p.warm for p in ps):
            raise ValueError("already warm")
        g = replace(g, tone="warm" if warm else "cool")
        ps = [replace(p, warm=warm) for p in ps]
    elif t == "make the arrangement slightly less symmetrical":
        j = next((i for i in range(len(ps)) if i not in locked), None)
        if j is None:
            raise ValueError("locked")
        ps[j] = replace(ps[j], y=ps[j].y + 6)
    else:
        raise ValueError("unsupported revision")
    if any(ps[i] != state.parts[i] for i in locked):
        raise ValueError("locked component")
    if not valid(g, ps):
        raise ValueError("hard requirement")
    if not judge(g, raster(paint(g, ps))):
        raise ValueError("visible requirements")
    return State(g, tuple(ps), locked)


def chain(text, lines, seed=5900000):
    p = parse(text)
    if p["status"] != "interpreted" or len(lines) > 12:
        raise ValueError("resolve initial intention or shorten chain")
    g = p["goals"][0]
    states = [State(g, build(g, seed, 0, "coherent"))]
    for line in lines:
        states.append(revise(states[-1], line, states[0]))
    return states


def trace(text, seed=5900000, partial=False, choice=None, write=False):
    result = interpretation(text)
    p = parse(text)
    if (
        p["status"] in ("conflict", "missing")
        or not p["goals"]
        or (p["unsupported"] and not partial)
    ):
        return result
    if choice is not None:
        if not 0 <= choice < len(p["goals"]):
            raise ValueError("clarification outside alternatives")
        g = p["goals"][choice]
    else:
        g = witness(p["goals"])
    if g is None:
        return result
    entries = []
    for i in range(8):
        ps = build(g, seed, i, "aware")
        if valid(g, ps):
            entries.append((grade(g, features(ps)), i, ps))
    if not entries:
        return dict(**result, delivery="no valid candidate")
    score, i, ps = max(entries, key=lambda v: v[0])
    blob = paint(g, ps)
    if write:
        name, blob = send(["f34", seed, text, i], blob)
        result["local"] = "target/o1/" + name
    rgb = raster(blob)
    obs = observe(rgb)
    goals = p["goals"] if choice is None else [g]
    visible = all(judge(goal, rgb) and accepts(goal, obs) for goal in goals)
    result.update(
        seed=seed,
        chosen=i,
        selection=[[s, j] for s, j, _ in entries],
        digest=digest(blob),
        observations=[dict(**asdict(a), kind=k) for a, k in obs],
        visible=visible,
        complete=visible and not p["unsupported"],
        resolved=choice,
        meaning="visible clauses only"
        if p["unsupported"]
        else "under the supplied vocabulary",
    )
    for o in result["observations"]:
        del o["phase"]
    return result


def replay(text, lines):
    states = chain(text, lines)
    history = []
    for i, s in enumerate(states):
        b = paint(s.goal, s.parts)
        history.append(
            dict(
                instruction=([text] + lines)[i],
                root=digest(encode(asdict(s))),
                parent=history[-1]["root"] if i else None,
                locked=s.locked,
                changed=[
                    j
                    for j, p in enumerate(s.parts)
                    if i and p != states[i - 1].parts[j]
                ],
                visible=judge(s.goal, raster(b)),
                digest=digest(b),
                goal=s.goal.record(),
            )
        )
    return history
