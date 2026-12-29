# SPDX-License-Identifier: MPL-2.0
"""Role separated blocks and frozen selection. Raw histories stay local."""

import sys, subprocess
from contextlib import contextmanager
from time import perf_counter_ns as clock
from a12 import BENCH
from m314_store import BASE, encode, read, save, signature, digest, exclusive
import lb_conserve as loss
import lb_identity as identity
import lb_cache as cache
import lb_dialogue as dialogue
import lb_transfer as transfer

PANELS = dict(
    smoke=(510000, 2),
    development=(520000, 12),
    calibration=(530000, 3),
    stable=(540000, 8),
    fresh=(550000, 128),
)


@contextmanager
def worker():
    with subprocess.Popen([BENCH], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as w:
        try:
            yield w
        finally:
            w.stdin.close()
        if w.wait():
            raise ValueError("math worker")


def block(n, w):
    t = clock()
    diag = dialogue.trial(n)
    elapsed = clock() - t
    return dict(
        loss=loss.trial(n),
        transfer=transfer.trial(n, w),
        identity=identity.trials(n),
        sessions=diag,
        session_ns=elapsed,
        bindings=dialogue.bindings(n),
        theseus=identity.readings(identity.gardens(n)),
        inventory={str(k): cache.trial(n, k) for k in (4, 64)},
    )


def records(number, panel, execute=False):
    if not __debug__ or not number.isdecimal() or not 1 <= int(number) <= 999:
        raise ValueError("run number or assertions")
    folder = BASE / "lb" / number / panel
    folder.mkdir(parents=True, exist_ok=True)
    start, count = PANELS[panel]
    modules = "lb_study lb_conserve lb_identity lb_dialogue lb_transfer lb_cache analog analog_world a12 ling_graph ling_parse ling_bind"
    tag = digest(
        encode(
            [
                sys.version,
                digest(BENCH.read_bytes()),
                signature(["experiments/" + d + ".py" for d in modules.split()]),
            ]
        )
    )
    out = []
    with exclusive(folder / "lock"), worker() as w:
        if execute:
            cache.check_adapter()
            cache.trial(510000, 4)
        for n in range(start, start + count):
            path = folder / f"{n}.bin"
            if execute and not path.exists():
                save(path, tag + str(n), block(n, w))
            out.append(read(path, tag + str(n)))
    return out


def disposition(r, mode):
    expected = [] if r["expected"] is None else [r["expected"]]
    return expected == r["choices"][mode]


def selection(rows):
    def conservation(m):
        scores = [(v["valid"], v["scores"][m]) for row in rows for v in row["loss"]]
        return sum(a == b[0] for a, b in scores), sum(b[1] for _, b in scores)

    def structure(m):
        return sum(
            v["decisions"][m] == v["oracle"] for row in rows for v in row["transfer"]
        )

    def identity_score(m):
        return sum(disposition(v, m) for row in rows for v in row["identity"])

    def reuse(m):
        services = [r["inventory"][k][m] for r in rows for k in ("4", "64")]
        return sum(a["correct"] for a in services), sum(a["kept"] for a in services)

    def edits(m):
        return sum(sum(row["sessions"][m]) for row in rows)

    return dict(
        conservation=max(("local", "reconstruct", "ledger"), key=conservation),
        structure=max(("goal", "shape"), key=structure),
        identity=max(
            ("continuity", "description", "nearest", "index"), key=identity_score
        ),
        reuse=max(
            ("selective", "dependencies", "local", "periodic", "stale"), key=reuse
        ),
        edits=max(("replay", "inverse", "snapshot"), key=edits),
    )
