# SPDX-License-Identifier: MPL-2.0
"""Streaming, payload-free reporting. Hash sets only, no text reservoir in memory."""

import csv, io, json, time, os
from collections import Counter, defaultdict
from b2_store import key
from b21_tasks import assess, fingerprints, STATES


def write(path, value):
    text = value if isinstance(value, str) else json.dumps(value, indent=2)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf8")
    for attempt in range(5):
        try:
            tmp.replace(path)
            return
        except PermissionError:
            if attempt == 4:
                raise
            time.sleep(0.1)


def usage(p):
    with os.scandir(p) as entries:
        return sum(f.stat().st_size for f in entries if f.is_file())


def extract(raw, k):
    if raw.get("done_reason") == "stop":
        try:
            a = json.loads(raw["response"])
            if type(a) == list and len(a) == k:
                return [s if type(s) == str else None for s in a]
        except (ValueError, TypeError, KeyError):
            pass
    return [None] * k


def ratio(x, y):
    return x / y if y else None


def gain(x, y):
    return x / y - 1 if x is not None and y else None


class Summary:
    def __init__(self):
        self.by = defaultdict(Counter)
        self.seen = defaultdict(set)
        self.sample = defaultdict(list)
        self.fixed = {}
        self.cost = Counter()
        self.read_seconds = 0

    def add(self, job, raw, rid):
        t = job["task"]
        f, m, k, arm = [job[x] for x in ("family", "model", "k", "arm")]
        mode = "single" if k == 1 else "batch"
        rows = [self.by[g] for g in ("all", f, m, mode, arm)]
        cost = self.cost
        cost["calls"] += 1
        if raw.get("done_reason") == "repeat_limit":
            cost["repeat_aborts"] += 1
        for field in ("ns", "prompt_eval_count", "eval_count", "cpu", "pkg"):
            if raw.get(field) is not None:
                cost[field] += raw[field]
            else:
                cost[field + "_missing"] += 1
        samples = raw.get("samples")
        if (
            samples
            and samples[0][2] is not None
            and samples[-1][2] is not None
            and samples[-1][2] >= samples[0][2]
        ):
            cost["gpu_mj"] += samples[-1][2] - samples[0][2]
        else:
            cost["gpu_missing"] += 1

        def inc(field, n=1):
            for row in rows:
                row[field] += n

        inc("calls")
        inc("ns", raw["ns"])
        inc("slots", k)
        decisions = []
        for j, text in enumerate(extract(raw, k)):
            status, strict = assess(t, text)
            decisions.append([status, strict])
            inc(status)
            inc("strict", int(strict))
            if text is not None:
                inc("parsed")
                exact, norm, pattern, semantic = fingerprints(t, text)
                decisions[-1].append(
                    dict(
                        first_exact=exact not in self.seen["exact"],
                        first_normal=norm not in self.seen["normal"],
                        first_verified=status == "verified"
                        and norm not in self.seen["verified"],
                    )
                )
                for name, h in zip(
                    ("exact", "normal", "pattern", "semantic"),
                    (exact, norm, pattern, semantic),
                ):
                    if h not in self.seen[name]:
                        inc("distinct_" + name)
                        self.seen[name].add(h)
                if status == "verified":
                    if norm not in self.seen["verified"]:
                        inc("unique_verified")
                        self.seen["verified"].add(norm)
                    self.seen[mode].add(norm)
                    self.seen[arm].add(pattern)
                    self.seen["family/" + f].add(pattern)
                    if arm == "fixed":
                        self.fixed.setdefault(pattern, self.by[arm]["ns"])
            strata = [status]
            if f == "arithmetic" and not strict:
                strata.append("strict_rejection")
            for stratum in strata:
                bucket = self.sample[stratum]
                item = (key([rid, j, 5521]), rid, j)
                if len(bucket) < 64 or item < bucket[-1]:
                    bucket.append(item)
                    bucket.sort()
                    del bucket[64:]
        return decisions

    def save(self, p, c, elapsed, reason, cache, job=None, final=False):
        g = self.by["all"]
        n = g["slots"]
        progress = dict(
            state=reason,
            elapsed_s=round(elapsed, 2),
            remaining_s=round(max(c["seconds"] - elapsed, 0), 2),
            requested=c["maximum"],
            raw=n,
            parsed=g["parsed"],
            **{k: g[k] for k in STATES},
            patterns=g["distinct_pattern"],
            unique_verified=g["unique_verified"],
            slots_s=ratio(n, elapsed),
            bytes=usage(p),
            cache=dict(cache),
            checkpoint="saved",
            model=job["model"] if job else None,
            family=job["family"] if job else None,
        )
        write(p / "progress.json", progress)
        print(json.dumps(progress), flush=True)
        if not final:
            return

        def rate(k):
            return ratio(len(self.seen[k]) * 1e9, self.by[k]["ns"])

        a = self.by["arithmetic"]
        uncertain = sum(g[k] for k in ("provisional", "disputed", "unassessed"))
        forecasts = dict(
            F01=ratio(g["parsed"], n),
            F02=ratio(a["verified"], a["slots"]),
            F03=ratio(a["verified"] - a["strict"], a["slots"]),
            F04="pending audit",
            F05="pending audit",
            F06=ratio(g["parsed"] - g["distinct_normal"], g["parsed"]),
            F07="pending audit",
            F08=gain(rate("batch"), rate("single")),
            F09=gain(rate("directed"), rate("fixed")),
            F10=ratio(uncertain, n),
            F11=1 - self.read_seconds * 1e9 / g["ns"]
            if self.read_seconds and g["ns"]
            else None,
            F12=ratio(
                sum(v > 0.75 * self.by["fixed"]["ns"] for v in self.fixed.values()),
                len(self.fixed),
            ),
        )
        write(
            p / "summary.json",
            dict(
                progress=progress,
                groups=self.by,
                forecast_estimates=forecasts,
                revalidation_s=self.read_seconds,
            ),
        )
        write(p / "generation-costs.json", dict(worker=self.cost, cache=cache))
        write(
            p / "validation-statistics.json",
            dict(
                counts=g,
                review_pending=uncertain,
                audit_sizes={k: len(v) for k, v in self.sample.items()},
            ),
        )
        write(
            p / "diversity-statistics.json", {k: len(v) for k, v in self.seen.items()}
        )
        write(p / "private-audit.json", self.sample)
        buf = io.StringIO()
        columns = sorted(g)
        out = csv.writer(buf, lineterminator="\n")
        out.writerow(["family"] + columns)
        for f in c["families"]:
            out.writerow([f] + [self.by[f][k] for k in columns])
        write(p / "family-statistics.csv", buf.getvalue())
        write(
            p / "summary.md",
            f"""# Library of AMIxandria | {reason}

{n} of {c["maximum"]} requested slots in {elapsed:.1f} active seconds. {g["parsed"]} parsed, {g["verified"]} controlled verifications, {g["unique_verified"]} distinct verified. {g["provisional"]} provisional, {g["disputed"]} disputed, {g["unassessed"]} unassessed, {g["rejected"]} rejected.

{g["calls"]} completed calls. {g["distinct_pattern"]} patterns. {progress["bytes"] / 1e6:.2f} MB at checkpoint. No training eligibility. Independent quality review pending.

Exploratory ratios use fractions. F03 is a rate difference. Partial and interrupted blocks may be imbalanced.

"""
            + "\n".join(
                f"* {k}  {v if type(v) != float else round(v, 5)}"
                for k, v in forecasts.items()
            ),
        )
