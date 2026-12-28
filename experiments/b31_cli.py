"""Opt-in persistence interface. All evaluation data stay outside the controller."""

import json, re, math
from b31_trial import guard, path, read, run, key, trajectory, play, N, now, stream
from b31_world import flower, visual_check, svg, mark, WHITE, RED, BLUE, INK
from o1_art import GOLD
from o1_ports import permit, publish, digest, encode


def demo(cal):
    t = now()
    rows = trajectory("art", "abrupt", 590000, N)
    r = play("art", rows, "floor", 690000, cal, trace=True)
    return dict(
        seed=590000,
        policy="floor",
        agent_seed=690000,
        calibration=cal,
        elapsed_ns=now() - t,
        requests=r["probes"],
        action_digest=r["actions"],
        events=[
            l
            for l in r["trace"]
            if l["probe"]
            or l["tick"] in (10, 90, 93, 133, 134, 155, 161, 163, 253, 255, 511)
        ],
    )


def ornament(seed, action):
    rng = stream(seed, "ornament")
    s = [mark("rect", [0, 0, 256, 256], INK)]
    for i in range(8):
        t = (2 * i + 1) * math.pi / 8

        def at(r, u=0):
            x = 128 + r * math.cos(t + u)
            return [
                x - (9 if action >= 2 and x > 137 else 0),
                128 + r * math.sin(t + u),
            ]

        for layer in range(3):
            a = 0.36 - 0.075 * layer
            span = 119 - layer * 8
            pts = sum(
                [
                    at(r, u)
                    for r, u in [
                        (16, 0),
                        (46, -a),
                        (73, -a * 0.62),
                        (105, -a * 0.78),
                        (span, 0),
                        (105, a * 0.78),
                        (73, a * 0.62),
                        (46, a),
                        (22, 0),
                    ]
                ],
                [],
            )
            s.append(
                mark(
                    "polygon",
                    pts,
                    (WHITE, INK, BLUE if action == 0 else RED)[layer],
                    INK,
                    1,
                )
            )
        s.append(mark("circle", [*at(86), 10], RED if action == 0 else BLUE, WHITE, 2))
        for z in range(2):
            s.append(mark("circle", [*at(42 + 16 * z), rng.randint(2, 5)], WHITE))
    s.append(mark("circle", [128, 128, 18], GOLD, INK, 3))
    return svg(s)


def gallery(n, data):
    prefix = "season-" + str(n) + "-"
    record = {}
    for label, tick in [
        ("initial", 0),
        ("obsolete", 134),
        ("recovered", 162),
        ("misled", 254),
    ]:
        event = next(l for l in data["events"] if l["tick"] == tick)
        b = flower(event["action"])
        name = prefix + label + ".svg"
        actual = publish(permit(name, digest(b)), b, lambda: digest(b))
        if (
            actual != b
            or visual_check(actual, event["lab_only"][1]) != event["verified"]
        ):
            raise ValueError("delivery")
        record[label] = dict(file=name, sha=digest(b), tick=tick)
    for a in (0, 3):
        name = prefix + f"ornament-{a}.svg"
        b = ornament(590000, a)
        if publish(permit(name, digest(b)), b, lambda: digest(b)) != b:
            raise ValueError("delivery")
    data["frames"] = record
    publish(permit(prefix + "trace.json", n), encode(data), lambda: n)
    return data


def main(args):
    try:
        guard()
        op, *tail = args
        if op in ("drift", "curiosity", "history"):
            if tail:
                raise ValueError("use environment persistence review N")
            n = 1
        else:
            if len(tail) != 1 or not re.fullmatch("[1-9][0-9]{0,4}", tail[0]):
                raise ValueError("positive number required")
            n = int(tail[0])
        if op == "pilot":
            return run("pilot" + str(n), True)
        if op == "run":
            from b31_supplement import run as extra

            run(n)
            return extra(n)
        if op in ("review", "compare", "history", "curiosity"):
            from b31_review import report

            data = report(n)
            if op == "history":
                data = {d: data[d]["dev"] for d in ("art", "measure")}
            if op == "curiosity":
                data = data["contrasts"]
        elif op in ("trace", "drift", "gallery"):
            data = demo(
                read(path(1 if op == "gallery" else n, "cal"), key())["art"]["data"]
            )
            if op == "gallery":
                data = gallery(n, data)
        else:
            raise ValueError("pilot/run/review/trace/gallery N")
        print(json.dumps(data, indent=2))
    except (OSError, ValueError, KeyError) as exc:
        raise SystemExit(f"persistence refused: {exc}")
