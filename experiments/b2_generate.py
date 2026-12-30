# SPDX-License-Identifier: MPL-2.0
"""Bounded request queue and language transformations."""

import time, json, random
from contextlib import ExitStack
from b2_store import Store
from b2_model import spec, worker, wording, intention, RepeatAbort


class Queue(ExitStack):
    def __init__(
        self, s, model, budget=500, seconds=1200, offline=False, *, retain_aborts=False
    ):
        super().__init__()
        self.s = s
        self.model = model
        self.start = time.monotonic()
        self.seconds = seconds
        self.left = budget
        self.offline = offline
        self.retain_aborts = retain_aborts
        self.call = None
        self.done = 0

    def request(self, req):
        def new():
            if self.left <= 0 or time.monotonic() - self.start >= self.seconds:
                raise RuntimeError("budget")
            if self.call is None:
                self.call = self.enter_context(worker(self.s.path, self.model))
            self.left -= 1
            self.s.stats["calls"] += 1
            try:
                r = self.call(req)
            except RepeatAbort as exc:
                if not self.retain_aborts:
                    raise
                r = exc.record
            for field in ("ns", "prompt_eval_count", "eval_count", "cpu", "pkg"):
                if field in r and r[field] is not None:
                    self.s.worker[field] += r[field]
            if r.get("samples"):
                lo, hi = r["samples"][0][2], r["samples"][-1][2]
                if lo is not None and hi is not None and hi >= lo:
                    self.s.worker["device_mj"] += hi - lo
            return r

        try:
            return self.s.get("raw", req, None if self.offline else new)
        except (RuntimeError, OSError, ValueError):
            self.s.event(self.s.identify("raw", req), "failed")
            raise

    def progress(self, n):
        self.done += 1
        if self.done % 50 == 0 or self.done == n:
            print(
                json.dumps(
                    dict(
                        done=self.done,
                        total=n,
                        eta_s=round(
                            (time.monotonic() - self.start)
                            * (n - self.done)
                            / self.done
                        ),
                        stats=self.s.stats,
                    )
                ),
                flush=True,
            )


def author(m, i, k, style, draw=0):
    if style == "menu":
        op, x, y = intention(i)
        forms = (
            [
                f"Add {x} and {y}",
                f"What is {x} plus {y}?",
                f"Find the sum of {y} and {x}",
                f"Compute {x} + {y}",
            ]
            if op == "add"
            else [
                f"Multiply {x} by {y}",
                f"What is {x} times {y}?",
                f"Find the product of {y} and {x}",
                f"Compute {x} * {y}",
            ]
        )
        schema = dict(
            type="array", minItems=k, maxItems=k, items=dict(type="string", enum=forms)
        )
        return spec(
            m,
            "Choose "
            + str(k)
            + " diverse questions from "
            + json.dumps(forms)
            + ". JSON array only.",
            schema,
            (510000 + i + draw) % 2147483647,
            draw,
            True,
        )
    p, schema = wording(i, k, style)
    op, x, y = intention(i)
    p = p.replace(
        "Include both digits exactly once per question, no answers.",
        f"Use literal numerals {x} and {y} once each. Never spell out numbers. Under 12 words. No explanations or solutions.",
    )
    r = spec(m, p, schema, (510000 + i + draw) % 2147483647, draw, True)
    if k == 1:
        r["limit"] = 96
    return r


def parse(r, k, style):
    try:
        if r["done_reason"] != "stop":
            raise ValueError
        out = (
            r["response"].splitlines() if style == "free" else json.loads(r["response"])
        )
        if (
            isinstance(out, list)
            and len(out) == k
            and all(isinstance(x, str) and 0 < len(x) <= 500 for x in out)
        ):
            return out
    except (ValueError, TypeError):
        pass
    return [None] * k


def generate(q, i, k, style, draw=0):
    q.s.group(["arithmetic", *intention(i)[1:]])
    req = author(q.model, i, k, style, draw)
    rid, r = q.request(req)
    pid, words = q.s.get(
        "parse", dict(parser=1, style=style, k=k), lambda: parse(r, k, style), [rid]
    )
    ids = []
    for j, t in enumerate(words):
        ident, _ = q.s.get(
            "word",
            dict(
                generator="B2/1",
                group=i,
                slot=j,
                style=style,
                author=q.model,
                lang="en",
                intent=intention(i),
            ),
            lambda: dict(
                text=t, status="generated" if t else "rejected", permissions=[]
            ),
            [pid],
        )
        ids.append(ident)
    return rid, r, words, ids


def design():
    for i in range(1000, 1100):
        style = "typed" if i < 1080 else ("chat" if i % 2 else "scene")
        for k in random.Random(552 + i).sample([1, 4], 2):
            yield i, k, style
    for i in range(1200, 1208):
        yield i, 1, "free"


if __name__ == "__main__":
    s = Store(scope="calibration")
    for m in ("small", "large"):
        with Queue(s, m, 208, 900) as q:
            for args in design():
                generate(q, *args)
                q.progress(208)
    s.close()
