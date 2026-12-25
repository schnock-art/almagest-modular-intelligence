"""Central gate audit and reversible synthetic model deltas. No selection here."""
from statistics import median
from m314_store import digest, encode


def delta(before, after, provenance):
    def flatten(model):
        return [v for row in model["w"] for v in row] + model["a"] + model["b"] + model["residual"]
    x, y = flatten(before), flatten(after)
    if len(x) != 67 or len(y) != 67:
        raise ValueError("unexpected network dimensions")
    return dict(base=digest(encode(before)), edited=digest(encode(after)),
                changes=[[i, a, b] for i, (a, b) in enumerate(zip(x, y))
                         if encode(a) != encode(b)], provenance=provenance)


def apply_delta(model, patch, reverse=False):
    import copy
    src, dst = ("edited", "base") if reverse else ("base", "edited")
    if digest(encode(model)) != patch[src]:
        raise ValueError("wrong source revision")
    result = copy.deepcopy(model)
    slots = [(row, i) for row in [*result["w"], result["a"], result["b"], result["residual"]]
             for i in range(len(row))]
    for index, old, new in patch["changes"]:
        row, i = slots[index]
        if row[i] != (new if reverse else old):
            raise ValueError("weight mismatch")
        row[i] = old if reverse else new
    if digest(encode(result)) != patch[dst]:
        raise ValueError("invalid target revision")
    return result


def patches(stage, data, fingerprint):
    for item in data:
        rows = item["rows"]
        pairs = []
        if stage == "m3.4.4":
            pairs = [(env, m["base"], m) for env, m in rows.items()]
        elif stage.startswith("m3.4.6"):
            pairs = [("1", rows["original"], rows["1"]),
                     ("2", rows["1"]["edited"], rows["2"])]
        for name, source, target in pairs:
            patch = delta(source, target["edited"], dict(stage=stage, seed=item["seed"],
                          cell=name, choice=target["choice"], fingerprint=fingerprint))
            updated = apply_delta(source, patch)
            if apply_delta(updated, patch, True) != source:
                raise ValueError("rollback failed")
            yield patch


def audit(stage, data):
    seeds = [item["rows"] for item in data]
    if len(seeds) != 5 or len(set(item["seed"] for item in data)) != 5:
        raise ValueError("expected five distinct seeds")
    if stage == "m3.3.5":
        ratios = {m: [median(d[f"stable/{n}"]["adaptive"]["ns"]/d[f"stable/{n}"][m]["ns"]
                             for d in seeds) for n in (1024, 8192)] for m in ("original", "compiler")}
        gain = max(ratios["original"])
        return gain <= .90 and max(ratios["compiler"]) <= 1.10, gain > 1, ratios
    if stage == "m3.4.0":
        controls = {"healthy", "shift", "announced", "extreme", "misleading"}
        alarms = [set(k for k, r in d.items() if r["first"][-1]) for d in seeds]
        false = sum(len(a & controls) for a in alarms)
        found = [len(a-controls) for a in alarms]
        return min(found) >= 14, false or sum(found) < 75*.75, dict(tp=found, fp=false)
    if stage == "m3.4.1":
        rates = [d[k]["selective"]["exact"] for d in seeds
                 for k in ("single", "shared", "regional", "learned")]
        hidden = sum(d["hidden"]["selective"]["singleton"] for d in seeds)
        saved = sum(r["exhaustive"]["probes"]-r["selective"]["probes"]
                    for d in seeds for r in d.values())
        rate = sum(rates)/640
        return rate >= .9 and saved > 0, hidden or rate < .75, dict(hit=rate, saved=saved, guesses=hidden)
    if stage == "m3.4.2":
        a = [x for d in seeds for group in d.values() for x in group]
        rate = sum(x["regret"] == 0 for x in a)/len(a)
        unsafe = sum(not x["safe"] for x in a)
        return rate >= .95, unsafe or rate < .8, dict(minimal=rate, unsafe=unsafe)
    if stage == "m3.4.3":
        vetted = [(k, x) for d in seeds for k, x in d.items() if x["choice"] is not None]
        unsafe = sum(k.startswith(("ambiguous", "upstream")) or x["errors"] != 0 for k, x in vetted)
        return len(vetted) >= 128, unsafe or len(vetted) < 96, dict(adopted=len(vetted), unsafe=unsafe)
    if stage == "m3.4.4":
        missed = sum(not d[k]["limited"] for d in seeds for k in ("conflict", "loss"))
        pairs = [(v["methods"]["original"], v["methods"][v["choice"]]) for d in seeds
                 for k, v in d.items() if k not in ("conflict", "loss")]
        before = sum(a["errors"] for a, b in pairs)
        after = sum(b["errors"] for a, b in pairs)
        aux = sum(b["aux"] for a, b in pairs)
        loss = sum(b["ordinary"]-a["ordinary"] for a, b in pairs)/(len(pairs)*256)
        return (after <= .8*before and loss <= .01 and not aux,
                missed or after >= before or loss > .03,
                dict(before=before, after=after, loss=loss, aux=aux, missed=missed))
    if stage == "m3.4.5":
        pairs = [(r["ridge"], r["full"]) for d in seeds for r in d.values()]
        loss = sum(x["loss"] for x, _ in pairs)/5120
        missed = sum(m["conflicts"] != 1 for d in seeds for r in d.values() for m in r.values())
        diff = sum(sum(x["final"])-sum(y["final"]) for x, y in pairs)
        return loss <= .02 and diff < 0, missed or loss > .05, dict(loss=loss, diff=diff, missed=missed)
    if stage.startswith("m3.4.6"):
        pairs = [(d["2"]["methods"]["original"], d["2"]["methods"]["selected"]) for d in seeds]
        if any(b["matched_tp"] != a["tp"] for a, b in pairs):
            raise ValueError("unmatched recall")
        old = [sum(a["matched"][:2]) for a, _ in pairs]
        new = [sum(b["matched"][:2]) for _, b in pairs]
        extra = sum(b["matched"][2]-a["matched"][2] for a, b in pairs)
        loss = sum(b["fp"]-a["fp"]+a["tp"]-b["tp"] for a, b in pairs)/2560
        return (all(x < y for x, y in zip(new, old)) and sum(new)*2 <= sum(old)
                and extra <= 0 and loss <= .01,
                sum(old) and (sum(new) >= sum(old) or loss > .03),
                dict(before=old, after=new, unseen_delta=extra, loss=loss))
    if stage != "m3.4":
        raise ValueError(stage)
    local, conventional, unsafe, differences = 0, 0, 0, []
    for d in seeds:
        diff = 0
        for regime, episodes in d.items():
            for e in episodes:
                a = e["target"]
                local += a["cost"]
                conventional += e["conventional"]["cost"]
                diff += e["correct"][1]-e["correct"][2]
                unsafe += int((a["adopted"] and not a["retired"] and e["correct"][1] != 32)
                              or (regime in ("healthy", "misleading") and a["adopted"])
                              or (regime == "regress" and not a["retired"])
                              or e["protected_changes"] != 0)
        differences.append(diff)
    return (local <= .9*conventional, unsafe or min(differences) < 0 or local >= conventional,
            dict(local=local, conventional=conventional, unsafe=unsafe, differences=differences))
