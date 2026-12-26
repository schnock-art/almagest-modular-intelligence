from regions import cv, np, frame, ground, detect, region, iou, order, now
from sources import panel
import random


def scene(seed, kind):
    rng = random.Random(seed)
    bg = np.full((800, 1200, 3), rng.randint(38, 82), np.uint8)
    x, y = rng.randint(36, 75), rng.randint(90, 180)
    if seed == 43000:
        x, y = 325, 250
    if seed == 43050:
        x, y = 105, 210
    if kind == "move":
        x += 490
        y += 175
    width = rng.randint(505, 570)
    a = -15.2 if seed % 2 else 15.2
    b = 35.6 if kind == "digit" else 33.6
    pts = np.float32(
        [[x, y], [x + width, y + 25], [x + width - 20, y + 330], [x + 8, y + 295]]
    )
    if seed == 43000:
        pts = np.float32([[325, 250], [875, 250], [875, 550], [325, 550]])
    for j in range(9):
        cv.putText(
            bg,
            "LAB 43.1",
            (rng.randrange(1200), rng.randrange(800)),
            0,
            1,
            (120,) * 3,
            2,
        )
    if kind == "background":
        cv.circle(bg, (890, 540), 210, (110, 80, 100), -1)
    if kind == "larger":
        cv.rectangle(bg, (660, 40), (1180, 700), (255,) * 3, -1)

    def place(img, p):
        mat = cv.getPerspectiveTransform(
            np.float32([[0, 0], [799, 0], [799, 399], [0, 399]]), p
        )
        cv.warpPerspective(
            img, mat, (1200, 800), dst=bg, borderMode=cv.BORDER_TRANSPARENT
        )

    if kind != "none":
        img = panel(a, b, {"duplicate": "conflict"}.get(kind, kind))
        if kind == "swap":
            img = np.roll(img, 200, axis=0)
        if kind == "missing":
            img[200:] = 255
        if kind == "dim":
            img = (img * np.array([0.78, 0.7, 0.64])).astype(np.uint8)
        place(img, pts)
    if kind == "second":
        place(panel(a, 12.8), pts + np.float32([550, 60]))
    noise = np.random.default_rng(seed).integers(-3, 4, bg.shape, dtype=np.int16)
    return frame(np.clip(bg + noise, 0, 255).astype(np.uint8)), pts, a, b


def run(e, seed):
    out = {}
    for kind in "base move digit background swap missing duplicate unit larger second none blur occlusion dim target".split():
        item, p, a, b = scene(seed, kind)
        key = "A" if kind == "target" else "B"
        q = key + " above 34 C"
        value = a if key == "A" else b
        want = (
            None
            if kind in ("none", "duplicate", "unit", "second", "missing")
            else value > 34
        )
        out[kind] = {}
        for (
            arm
        ) in "typed binary manual box gray quad multi retry small oracle half".split():
            t = now()
            if arm in ("typed", "binary"):
                r = e.run(item, q, arm)
            else:
                manual = p if arm in ("manual", "oracle") and kind != "none" else None
                mode = (
                    "box"
                    if arm in ("manual", "box")
                    else arm
                    if arm in ("gray", "retry", "multi")
                    else "quad"
                )
                r = ground(
                    e,
                    item,
                    q,
                    mode,
                    manual,
                    width=600 if arm == "small" else 800,
                    scale=0.5 if arm == "half" else 1,
                )
            ns = now() - t
            m = next(
                (x["measure"] for x in r["readings"] if x["instrument"] == key), None
            )
            exact = bool(m and m["value"] == value and m["unit"] == "C")
            selected = r.get("selected")
            props = r.get("regions", [])
            overlaps = [iou(x["polygon"], p) if kind != "none" else 0 for x in props]
            match = max(overlaps, default=0)
            corner = (
                float(
                    np.linalg.norm(
                        order(props[overlaps.index(match)]["polygon"]) - order(p),
                        axis=1,
                    ).mean()
                )
                if match >= 0.5
                else None
            )
            out[kind][arm] = dict(
                answer=r["answer"],
                want=want,
                measure=m,
                value=value,
                success=r["answer"] == want and (want is None or exact),
                exact=exact,
                reason=r["refusal"],
                ns=ns,
                calls=r.get("calls", 2),
                count=len(props),
                iou=match,
                corner=corner,
                selected=iou(selected["polygon"], p)
                if selected and kind != "none"
                else 0,
                bytes=r["copy_bytes"],
                timers=[
                    r.get("proposal_ns", 0),
                    r.get("rectification_ns", 0),
                    r["ocr_ns"],
                ],
                raw=[[t["text"], t["confidence"]] for t in r["tokens"]],
                attempts=[
                    [[t["text"], t["confidence"]] for t in z["tokens"]]
                    for z in r.get("attempts", [])
                ],
            )
    # Only reuse geometry on identical pixels from the same simulated stream.
    for policy in ["periodic", "conditional"]:
        previous = None
        rs = None
        for j in range(6):
            item, *_ = scene(seed, "base" if j < 4 else "move")
            t = now()
            refresh = (
                previous is None
                or (policy == "periodic" and j % 3 == 0)
                or not np.array_equal(previous, item.rgb)
            )
            if refresh:
                rs = detect(item, scale=1)[0]
            else:
                rs = [region(item, x["polygon"], "validated") for x in rs]
            result = ground(e, item, "B above 34 C", proposals=rs)
            previous = item.rgb
            out.setdefault("stream", {}).setdefault(policy, []).append(
                dict(
                    ns=now() - t,
                    refresh=refresh,
                    calls=result["calls"],
                    answer=result["answer"],
                )
            )
    return out


def decision(rows):
    gains = []
    unsafe = False
    for row in rows:
        score = 0
        for k, c in row.items():
            if k == "stream":
                continue
            m, f = c["multi"], c["typed"]
            score += int(m["success"]) - int(f["success"])
            if m["answer"] is not None and m["answer"] != m["want"]:
                unsafe = True
        gains.append(score)
    if unsafe or sum(gains) <= 0:
        return "reject"
    return "accept" if min(gains) > 0 and sum(gains) >= 8 else "inconclusive"
