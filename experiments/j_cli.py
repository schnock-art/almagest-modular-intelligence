"""Opt-in calibration, allocation and exhibition."""

import json, re
from j_trial import guard, key, path, read, run, calibrate
from j_garden import (
    goal,
    draw_garden,
    tapestry,
    scene,
    svg,
    raster,
    digest,
    encode,
    mark,
    math,
    INK,
    BLUE,
    WHITE,
    GOLD,
    RED,
)
from j_policy import allocate
from j_observer import observe
from o1_ports import permit, publish


def model(n):
    cp = read(path(n, "cal"), key())
    if calibrate(cp["cal"]["data"]) != cp["fit"]["data"]:
        raise ValueError("invalid calibration")
    return cp["fit"]["data"]["broad"]


def reef():
    s = [mark("rect", [0, 0, 256, 256], INK)]
    for i in range(7):
        for j in range(8):
            pts = []
            for l in range(61):
                a = math.tau * l / 60
                r = 9 + 3 * math.cos(5 * a + i * 0.63) + 1.5 * math.sin(10 * a)
                x = 19 + 36 * i + 4 * math.sin(j * 0.8 + i)
                y = 17 + 31.6 * j + 3 * math.cos(i + j * 0.6)
                pts.extend([x + r * math.cos(a), y + r * math.sin(a)])
            s.append(
                mark(
                    "polygon",
                    pts,
                    (BLUE, RED, INK)[(i + j) % 3],
                    (GOLD, WHITE)[j % 2],
                    1,
                )
            )
    return svg(s)


def trace(n, limit=8):
    g = goal(190031, "vine", "native")
    data, c = allocate(g, model(n), "adaptive", limit, True)
    return dict(
        goal=g,
        history=key(),
        policy="stop at .8 else highest confidence then warm area",
        decision=data,
        selected=c,
        scope="hypothetical, empirical support from calibration run only",
        support=model(n),
        limits="shared resvg, unobserved disturbance possible",
    )


def gallery(num, n):
    prefix = f"garden-{num}-"

    def export(name, b):
        file = prefix + name + ".svg"
        actual = publish(permit(file, digest(b)), b, lambda: digest(b))
        if actual != b or raster(actual).std() < 8:
            raise ValueError("publication")
        return dict(file=file, sha=digest(b))

    out = {}
    for label, b in [
        ("botanical", draw_garden(304)),
        ("tapestry", tapestry(2)),
        ("reef", reef()),
    ]:
        out[label] = export(label, b)
    d = trace(n)
    g = d["goal"]
    out["allocation"] = d
    for i, c in enumerate(d["decision"]["candidates"]):
        b = svg(scene(g, c))
        if digest(b) != d["decision"]["predictions"][i]["sha"]:
            raise ValueError("forecast mutation")
        info = export("option-" + str(i), b)
        info["observed"] = observe(g, b)
        out[str(i)] = info
    out["revision"] = []
    for step in [False, True]:
        c = dict(d["selected"], ink=GOLD, radius=8, front=True, under=step, stroke=6)
        b = svg(scene(g, c))
        info = export("under" if step else "over", b)
        info.update(parameters=c, observation=observe(g, b))
        out["revision"].append(info)
        if info["observation"]["valid"]:
            break
    publish(permit(prefix + "record.json", n), encode(out), lambda: n)
    return out


def main(args):
    try:
        guard()
        op, *rest = args
        if op.lower().rstrip(".") == "draw a recursive geometric garden" and not rest:
            b = draw_garden(304)
            print(
                json.dumps(
                    dict(
                        state="hypothetical",
                        goal=op,
                        sha=digest(b),
                        bytes=len(b),
                        ink_std=float(raster(b).std()),
                        limitation="ornamental ink only, outside calibrated core tasks",
                    )
                )
            )
            return
        if len(rest) > 1 or rest and not re.fullmatch("[1-9][0-9]{0,4}", rest[0]):
            raise ValueError("positive run number")
        n = int(rest[0]) if rest else 1
        if op == "run":
            return run(n)
        if op == "pilot":
            return run("pilot" + str(n), True)
        if op in ("review", "compare"):
            from j_review import review

            return review(n)
        if op == "gallery":
            if not rest:
                raise ValueError("explicit exhibition number required")
            data = gallery(n, 1)
        elif op == "calibrate":
            data = model(n)
        elif op in ("explain", "budget"):
            data = trace(n)
        else:
            raise ValueError("pilot/run/review/calibrate/budget/gallery")
        print(json.dumps(data, indent=2))
    except (KeyError, OSError, ValueError) as e:
        raise SystemExit(f"calibration refused: {e}")
