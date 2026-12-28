"""Exploratory CPU lifecycle windows. All operations and labels stay local."""

import time, tracemalloc, json, statistics
from k1_core import np, rng, sample, setup, learn, fit, unit, relative, apply, diversity
from k1_port import Slot, offer, adapter, relative_head, active
from e1_energy import Package


def jobs(seed):
    a, b, x, y, u, v, p = setup("layout", seed)
    draw = lambda role, n: sample("layout", rng(seed, role), n)
    r, rv = draw("validation", 128)
    q, truth = draw("final", 256)
    ca, cb = a(p[:64]), b(p[:64])
    z = a(x)
    query = b(q)
    donor = fit(z, y)
    local = fit(b(u), v)
    head = relative_head(z, y, ca)
    compact = unit(cb).T @ head[0], head[1]
    norm = unit(cb).T
    reg = adapter(ca, cb, "ridge")
    signed = apply(head, relative(query, cb))
    assert np.allclose(signed, apply(compact, unit(query)), atol=1e-12, rtol=0)
    ticket = offer("layout", a, b, p[:64], head, cb, "donor")
    slot = Slot("layout", b, local)

    def restore():
        slot.installed = (ticket, head, cb)
        slot.rollback()

    def guard():
        return slot.certify(ticket, p[:64], head, cb, r, rv[:, 0], "recipient")

    def pair():
        return p[:64].copy()

    def install():
        obs = pair()
        c = b(obs)
        h = relative_head(z, y, a(obs))
        record = offer("layout", a, b, obs, h, c, "donor")
        status = slot.certify(record, obs, h, c, r, rv[:, 0], "recipient")
        slot.rollback()
        return status

    def lifecycle():
        left = learn(draw("school-a", 512)[0], rng(seed, "init-a"))
        right = learn(draw("school-b", 512)[0], rng(seed, "init-b"))
        own = fit(right(u), v)
        obs = pair()
        h = relative_head(left(x), y, left(obs))
        c = right(obs)
        record = offer("layout", left, right, obs, h, c, "donor")
        s = Slot("layout", right, own)
        status = s.certify(record, obs, h, c, r, rv[:, 0], "recipient")
        pred = s.predict(q)
        s.rollback()
        return status, int(((pred[:, 0] > 0) == truth[:, 0]).sum())

    probes = {k: draw(f"diagnose-{k}", 32) for k in (8, 12, 16)}
    methods = dict(
        native=lambda: apply(local, b(q)) > 0,
        anchor=lambda: apply(head, relative(b(q), cb)) > 0,
        preunit=lambda: apply(head, unit(b(q)) @ norm) > 0,
        compact=lambda: apply(compact, unit(b(q))) > 0,
        ridge=lambda: apply(donor, apply(reg, b(q))) > 0,
    )
    stages = dict(
        train=lambda: learn(draw("school-a", 512)[0], rng(seed, "init-a")),
        donor=lambda: fit(z, y),
        local=lambda: fit(b(u), v),
        copy=pair,
        screen=lambda: diversity(b(p), 8),
        encoding=lambda: (a(p[:64]), b(p[:64])),
        fit_head=lambda: relative_head(z, y, ca),
        adapter=lambda: adapter(ca, cb, "ridge"),
        linear=lambda: adapter(ca, cb, "linear"),
        conversion=lambda: relative(query, cb),
        validation=guard,
        install=install,
        rollback=restore,
        full=lifecycle,
        all_active=lambda: active(a, b, p, z, y, donor, probes),
    )
    return (
        methods,
        stages,
        truth,
        dict(
            encoder=b.centers.nbytes + b.offset.nbytes + b.mask.nbytes,
            paired_input=p[:64].nbytes,
            anchor=cb.nbytes + sum(v.nbytes for v in head),
            compact=sum(v.nbytes for v in compact),
            native=sum(v.nbytes for v in local),
            adapter=sum(v.nbytes for v in reg),
        ),
    )


def measure():
    pack = Package()
    try:
        windows = []
        stages = {}
        accepted = correct = 0
        for seed in range(1600000, 1600016):
            methods, ops, y, storage = jobs(seed)
            status, count = ops["full"]()
            accepted += status == "accepted"
            correct += count
            for key, f in ops.items():
                rounds = 2 if key in ("train", "full", "all_active") else 10
                f()
                tick = time.perf_counter_ns()
                for _ in range(rounds):
                    f()
                elapsed = (time.perf_counter_ns() - tick) / rounds
                tracemalloc.start()
                f()
                peak = tracemalloc.get_traced_memory()[1]
                tracemalloc.stop()
                stages.setdefault(key, []).append((elapsed, peak))
            names = list(methods)
            rng(seed, "window").shuffle(names)
            block = {}
            for name in names:
                f = methods[name]
                ref = f()
                if name in ("preunit", "compact"):
                    assert np.array_equal(ref, methods["anchor"]())
                before = pack.read()
                cpu = time.process_time_ns()
                start = time.perf_counter_ns()
                for _ in range(4096):
                    last = f()
                elapsed = time.perf_counter_ns() - start
                used = time.process_time_ns() - cpu
                after = pack.read()
                assert np.array_equal(last, ref)
                wins = int((ref[:, 0] == y[:, 0]).sum())
                block[name] = [
                    elapsed,
                    used,
                    (after - before) * 3.6e-9 if after > before else None,
                    wins,
                ]
            windows.append(block)
    finally:
        pack.close()
    summary = {}
    for name in windows[0]:
        t, c, e, w = zip(*(b[name] for b in windows))
        summary[name] = [
            statistics.median(t) / 4096,
            statistics.median(c) / 4096,
            sum(e) / (4096 * sum(w)) if None not in e else None,
            sum(w),
        ]
    return dict(
        windows=windows,
        summary=summary,
        full_accepted=accepted,
        full_correct=correct,
        storage=storage,
        phases={k: np.median(v, axis=0).tolist() for k, v in stages.items()},
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("assertions required")
    print(json.dumps(measure(), indent=2))
