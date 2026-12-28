"""Replay plus separate formula and pixel audits. Never rasterise supplied bytes."""

import json, sys, subprocess, math
from a12 import exchange, program, BENCH
from f12_trial import records, trial, pool, draw, raster, cv, np, ART, grades


def audit(n):
    key, rows = records(n)
    count = 0
    close = 0
    with subprocess.Popen([BENCH], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as w:
        for r in rows:
            s = r["seed"]
            t = json.loads(json.dumps(trial(s)))
            for k in ("ns", "times"):
                t.pop(k)
                r.pop(k)
            assert t == r
            d = r["demand"]
            ps = list(pool(s + 5000, "random"))
            for op, i in d["winners"].items():
                if i is None:
                    assert all(sum(p) > 2 for p in ps)
                    continue
                p = [x / 2 for x in ps[i]]
                assert (
                    sum(p) <= 1
                    and abs(
                        1
                        - sum(max(0, a - b) for a, b in zip(d["actual"], p))
                        - d["utility"][op]
                    )
                    < 1e-12
                )
            nflowers = r["n"]
            table = {}
            for i, p in enumerate(pool(s, "random")):
                blob = draw(nflowers, p)
                import xml.etree.ElementTree as ET

                pts = [
                    (float(m.attrib["cx"]), float(m.attrib["cy"]))
                    for m in ET.fromstring(blob)
                    if m.attrib.get("fill") == "#d32748"
                ]
                assert len(pts) == nflowers and all(
                    math.dist(a, b) > 10 for j, a in enumerate(pts) for b in pts[:j]
                )
                close += int(
                    any(
                        math.dist(a, b) <= 26
                        for j, a in enumerate(pts)
                        for b in pts[:j]
                    )
                )
                if str(i) not in r["pixels"]:
                    assert any(v <= 14 or v >= 242 for pt in pts for v in pt)
                    continue
                assert all(14 <= v <= 242 for pt in pts for v in pt)
                rgb = raster(blob)
                mask = (rgb[:, :, 0] > 190) & (rgb[:, :, 1] < 65)
                _, _, _, c = cv.connectedComponentsWithStats(mask.astype(np.uint8))
                centres = c[1:] + 0.5
                mid = centres.mean(axis=0)
                rad = np.linalg.norm(centres - mid, axis=1).mean()
                success = (
                    len(centres) == nflowers
                    and np.linalg.norm(mid - 128) <= 25
                    and 55 <= rad <= 78
                )
                count += int(success != r["pixels"][str(i)][0])
                table[i] = [
                    max(0, 1 - abs(x - y) / z)
                    for x, y, z in zip(p, ART, (0.45, 0.45, 0.55, 0.75))
                ]
            for op, f in [
                ("min", min),
                ("product", math.prod),
                ("weighted", lambda a: sum(a) + a[0]),
            ]:
                assert (
                    max(table, key=lambda i: f(table[i]), default=None)
                    == r["winners"][op][-1]
                )
            space = dict(frame=1, unit="pixel")
            p = ps[0]
            g = grades(p, ART)
            for j, scale in enumerate((0.45, 0.45, 0.55, 0.75)):
                x = abs(p[j] - ART[j])
                got = exchange(
                    w,
                    program(
                        [
                            dict(reading=[space, x]),
                            dict(curve=[space, dict(triangle=[-scale, 0, scale])]),
                            dict(grade=0.8),
                        ],
                        ("membership", 0, 1),
                        ("product", 3, 2),
                    ),
                )
                assert abs(got["Ok"][-1]["grade"] - 0.8 * g[j].value) < 1e-10
        w.stdin.close()
    return dict(
        key=key,
        replayed=len(rows),
        second_mask_disagreements=count,
        close_envelopes=close,
        rust_products=len(rows) * 4,
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("enable assertions")
    print(json.dumps(audit(int(sys.argv[1]))))
