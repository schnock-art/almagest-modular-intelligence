"""No workload names, registry semantics, evaluation rows or expected winners."""
from statistics import median


def diagnose(samples, counts, trials, seed_order, cost, horizon=100):
    if not 1 <= len(counts) <= 8 or not 1 <= len(samples) <= 16 or len(trials) > 4:
        raise ValueError("budget")
    if any(n <= 0 for n in counts.values()) or any(
            t <= 0 or d.keys() != counts.keys() or min(d.values()) < 0 or sum(d.values()) > t
            for t, d in samples):
        raise ValueError("invalid or overlapping trace")
    shares = [{k: x/t for k,x in d.items()} for t,d in samples]
    share = {k: median(s[k] for s in shares) for k in counts}
    rank = sorted(counts, key=share.get, reverse=True)
    first = rank[0]
    gap = share[first] - (share[rank[1]] if len(rank)>1 else 0)
    support = sum(all(s[first]>s[k] for k in counts if k!=first) for s in shares)/len(shares)
    resolved = len(samples)>=3 and share[first]>=.45 and gap>=.15 and support==1
    freq = {k: median(d[k]/n for _,d in samples)*n for k,n in counts.items()}
    forecasts = {}
    for key, rows in trials.items():
        if len(rows)!=3 or not all(ok and a>0 and b>0 for a,b,ok in rows):
            continue
        gains = [(a-b)/a for a,b,_ in rows]
        forecasts[key] = dict(gain=median(gains), floor=min(gains),
                              saved_ns=median(a-b for a,b,_ in rows))
    choices = [k for k,r in forecasts.items() if r["floor"]>0 and r["gain"]>=.05]
    best = max(choices,key=lambda k:forecasts[k]["gain"],default=None)
    # Charge all observed calibration work, including unsuccessful trials.

    return dict(rank=rank, share=share, support=support, gap=gap,
                half_gain=share[first]/2, ideal_speedup=1/(1-share[first]/2),
                measure_more=not resolved, call=first if resolved else None,
                controls=dict(random=seed_order[0], exclusive=max(counts,key=samples[-1][1].get),
                              frequency=max(counts,key=freq.get), cache=max(counts,key=samples[0][1].get),
                              amdahl=first), forecasts=forecasts, trial=best,
                invest=best if best and horizon*forecasts[best]["saved_ns"]>cost else None)


