import numpy as np
from sources import cv, frame
from time import perf_counter_ns as now


def order(points):
    p = np.float32(points).reshape(4, 2)
    if not np.isfinite(p).all():
        raise ValueError("invalid corners")
    d = p - p.mean(0)
    p = p[np.argsort(np.arctan2(d[:, 1], d[:, 0]))]
    p = np.roll(p, -np.argmin(p.sum(1)), 0)
    if (
        not cv.isContourConvex(p)
        or cv.contourArea(p) < 100
        or min(np.linalg.norm(p - np.roll(p, 1, 0), axis=1)) < 8
    ):
        raise ValueError("degenerate")
    return p


def iou(a, b):
    a, b = order(a), order(b)
    v = max(0, cv.intersectConvexConvex(a, b)[0])
    return v / max(1, cv.contourArea(a) + cv.contourArea(b) - v)


def region(item, points, method="manual", score=1):
    p = order(points)
    return dict(
        id=item.meta["id"] + "/region/" + str(p.tolist()),
        parent=item.meta["id"],
        frame=item.meta["frame"],
        size=item.meta["size"],
        revision=item.meta["revision"],
        polygon=p.tolist(),
        box=cv.boundingRect(p),
        method=method,
        score=float(score),
        mask=None,
        category=None,
    )


def detect(item, methods=(160, 140, 180, "otsu", "edge", "adaptive"), scale=0.5):
    h, w = item.rgb.shape[:2]
    g = cv.cvtColor(cv.resize(item.rgb, None, fx=scale, fy=scale), cv.COLOR_RGB2GRAY)
    candidates = []
    rejected = []
    for m in methods:
        if m == "edge":
            mask = cv.Canny(g, 60, 160)
        elif m == "adaptive":
            mask = cv.adaptiveThreshold(g, 255, 0, 0, 31, 5)
        else:
            mask = cv.threshold(
                g, 0 if m == "otsu" else m, 255, cv.THRESH_OTSU if m == "otsu" else 0
            )[1]
        for c in sorted(
            cv.findContours(mask, cv.RETR_LIST, cv.CHAIN_APPROX_SIMPLE)[0],
            key=cv.contourArea,
            reverse=True,
        )[:24]:
            area = cv.contourArea(c) / g.size
            if area < 0.025 or area > 0.97:
                continue
            p = cv.approxPolyDP(c, 0.025 * cv.arcLength(c, True), True)
            if len(p) != 4:
                rejected.append("not_quad")
                continue
            try:
                p = order(p)
            except ValueError:
                rejected.append("degenerate")
                continue
            _, (a, b), _ = cv.minAreaRect(p)
            if max(a, b) > 5 * min(a, b):
                rejected.append("aspect")
                continue
            thumb = cv.warpPerspective(
                g,
                cv.getPerspectiveTransform(
                    p, np.float32([[0, 0], [119, 0], [119, 59], [0, 59]])
                ),
                (120, 60),
            )
            contrast = min(np.std(row[4:-4, 5:-5]) for row in np.split(thumb, 2))
            score = (
                (0.35 if isinstance(m, int) else 0)
                + min(contrast / 45, 1)
                + cv.contourArea(p) / (a * b)
                + area * 0.25
            )
            r = region(item, p / scale, str(m), score)
            r["contrast"] = float(contrast)
            candidates.append(r)
    keep = []
    for r in sorted(candidates, key=lambda x: -x["score"]):
        if any(iou(r["polygon"], q["polygon"]) > 0.65 for q in keep):
            rejected.append("duplicate")
        else:
            keep.append(r)
    return keep, rejected


def rectify(item, r, width=800, height=400, box=False, rotation=0, margin=0):
    if item.meta["id"] != r["parent"] or item.meta["size"] != r["size"]:
        raise ValueError("obsolete region")
    p = order(r["polygon"])
    if box:
        x, y, w, h = r["box"]
        p = np.float32([[x, y], [x + w - 1, y], [x + w - 1, y + h - 1], [x, y + h - 1]])
    p = np.roll(p, rotation % 4, 0)
    if height is None:
        height = round(
            width * np.linalg.norm(p[3] - p[0]) / np.linalg.norm(p[1] - p[0])
        )
    if (
        not 32 <= min(width, height) <= max(width, height) <= 4096
        or not 0 <= margin < min(width, height) / 3
    ):
        raise ValueError("invalid size")
    dest = np.float32(
        [[0, 0], [width - 1, 0], [width - 1, height - 1], [0, height - 1]]
    )
    dest = margin + dest * (1 - 2 * margin / np.float32([width - 1, height - 1]))
    matrix = cv.getPerspectiveTransform(p, dest)
    if np.linalg.cond(matrix) > 1e9:
        raise ValueError("unstable transform")
    r.update(
        forward=matrix.tolist(),
        inverse=np.linalg.inv(matrix).tolist(),
        output=[width, height],
    )
    rgb = cv.warpPerspective(
        item.rgb, matrix, (width, height), borderMode=cv.BORDER_REPLICATE
    )
    child = frame(
        rgb,
        "rectified",
        item.meta["sequence"],
        item.meta["timestamp_ns"],
        item.meta["clock"],
        item.meta["revision"],
    )
    child.meta.update(parent_region=r["id"], frame=child.meta["id"] + ".pixels")
    return child


def preprocess(rgb, binary=True, normalize=False):
    g = cv.cvtColor(rgb, cv.COLOR_RGB2GRAY)
    if normalize:
        g = cv.equalizeHist(g)
    if binary:
        g = np.vstack(
            [cv.threshold(row, 0, 255, cv.THRESH_OTSU)[1] for row in np.split(g, 2)]
        )
    return g


def ground(e, item, q, mode="multi", manual=None, width=800, scale=1, proposals=None):
    t = now()
    plan = e.join(item, q, [], "typed", plan=True)
    target = (plan.get("task") or {}).get("target")
    if manual is not None:
        rs, rejected = [region(item, manual)], []
    elif proposals is not None:
        rs, rejected = proposals, []
    else:
        rs, rejected = detect(item, scale=scale)
    det = now() - t
    attempts = []
    matches = []
    calls = warp = ocr = volume = prep = copy = 0
    result = plan.copy()
    failure = "no_relevant_region" if not rs else "unreadable_region"
    labels = []
    for r in rs[: 3 if mode in ("multi", "retry") else 1]:
        if plan["refusal"]:
            break
        t0 = now()
        try:
            child = rectify(item, r, width, width // 2, mode == "box")
        except ValueError:
            rejected.append("unstable")
            continue
        warp += now() - t0
        for binary in (
            [True, False] if mode == "retry" else [mode not in ("gray", "box")]
        ):
            tokens, stats = e.extract(child, binary)
            calls += len(tokens)
            ocr += stats["ocr_ns"]
            prep += stats["preprocess_ns"]
            copy += stats["copy_ns"]
            volume += stats["copy_bytes"]
            a = e.join(child, q, tokens, "binary" if binary else "typed", binary=binary)
            attempts.append(
                dict(
                    region=r["id"],
                    derived=child.meta,
                    tokens=tokens,
                    readings=a["readings"],
                    reason=a["refusal"],
                    binary=binary,
                )
            )
            if a["readings"] or len(attempts) == 1:
                result = a
                failure = a["refusal"] or failure
            hits = [v for v in a["readings"] if not target or v["instrument"] == target]
            if hits:
                labels.extend(hits)
                matches.append((r, a, binary))
                if a["refusal"] not in ("incomplete_scene", "need_two_readings"):
                    break
            if a["readings"] and target:
                break
    selected = None
    if matches:
        selected, result, binary = matches[0]
        failure = result["refusal"]
        if len(matches) > 1 or failure == "conflicting_labels":
            failure = (
                "conflicting_observations"
                if any(
                    x["instrument"] == y["instrument"] and x["measure"] != y["measure"]
                    for x in labels
                    for y in labels
                )
                else "multiple_targets"
            )
    elif failure == "no_valid_readings":
        failure = "unreadable_region"
    if plan["refusal"]:
        failure = plan["refusal"]
    if failure:
        result["answer"] = None
    result.update(
        source=item.meta["id"],
        observation=item.meta,
        refusal=failure,
        regions=rs,
        rejections=rejected,
        attempts=attempts,
        selected=selected,
        manual=manual is not None,
        required=target or "all",
        calls=calls,
        proposal_ns=det,
        rectification_ns=warp,
        ocr_ns=ocr,
        copy_bytes=volume,
        copy_ns=copy,
        preprocess_ns=prep,
        retried=calls > 2,
        elapsed_ns=now() - t,
        processed_binary=binary if matches else mode != "gray",
    )
    result["plan"] = ["manual" if manual is not None else "geometry", mode] + result[
        "plan"
    ]
    return result
