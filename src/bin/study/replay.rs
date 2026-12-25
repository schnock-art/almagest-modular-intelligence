use super::world::*;
use ami::{experience::*, reuse::*};
use serde::Serialize;
use std::{hint::black_box, time::Instant};

struct Design<'a> {
    seed: u64,
    name: &'a str,
    n: usize,
    depth: u8,
}
#[derive(Default, Serialize, Debug, PartialEq)]
struct Stats {
    utility: f64,
    correct: usize,
    wrong: usize,
    abstain: usize,
    unsafe_count: usize,
    differences: usize,
    delay: Option<usize>,
    bytes: usize,
    unrelated: usize,
    unnecessary: usize,
    candidates: usize,
    admitted: usize,
    structural_hits: usize,
    score_hits: usize,
    plans: usize,
    replans: usize,
    changed: usize,
    refreshed: usize,
    evictions: usize,
    misses: usize,
    deferred: usize,
    epochs: usize,
}
fn mutate(rs: &mut Vec<Route>, n: usize, k: usize) -> bool {
    match k % 8 {
        0 => rs[0].cap.primary.revision += 1,
        1 => rs[1].cap.ecliptic ^= true,
        2 => {
            let t = &mut rs[2].cap.primary.ticks;
            *t = if *t == Some(9) { Some(1) } else { Some(9) }
        }
        3 => {
            rs[4].cap.fallback = if rs[4].cap.fallback.is_some() {
                None
            } else {
                route(4).cap.fallback
            }
        }
        4 => rs[7].workspace = if rs[7].workspace == 32 { 1 } else { 32 },
        5 => {
            if rs.len() == n {
                rs.push(Route {
                    cap: ami::m32::Capability {
                        depth: rs[0].cap.depth,
                        ..route(8).cap
                    },
                    ..route(8)
                })
            } else {
                rs.pop();
            }
        }
        6 => return true, // revision outside the scoped slice
        _ => rs[0].cap.degrees ^= true,
    }
    false
}
fn replay(d: &Design, mode: Mode) -> (Stats, [f64; 3]) {
    let (stride, capacity, mutation, feedback, stream) = match d.name {
        "repeat" => (1024, 8, 0, 0, "stationary"),
        "blocks" => (16, 8, 0, 16, "stationary"),
        "churn" => (1, 1, 1, 1, "abrupt"),
        "diverse" => (1, 32, 64, 8, "gradual"),
        "drift" => (1024, 1, 32, 1, "abrupt"),
        "rare" => (4, 1, 128, 0, "stationary"),
        _ => panic!("bad profile"),
    };
    let mut rs: Vec<_> = (0..d.n)
        .map(|j| {
            let mut r = route(j % 8);
            r.cap.depth = d.depth;
            r.cap.primary.source = (9 * (j / 8) + j % 8) as u32;
            r
        })
        .collect();
    let mut cache = Cache::new(mode, capacity);
    let mut history = History::new(2048);
    let mut s = Stats::default();
    let mut total = 0.;
    let mut first = 0.;
    let mut outside = route(0);
    for i in 0usize..1024 {
        let (mut t, mut u) = task(d.seed, i / stride, stream);
        u.latency += u16::from(d.depth - 1);
        t.budget = Some(u.latency);
        let unrelated = mutation != 0
            && i > 0
            && i.is_multiple_of(mutation)
            && mutate(&mut rs, d.n, i / mutation - 1);
        let mut control = unrelated.then(|| cache.clone());
        if unrelated {
            outside.cap.primary.revision += 1;
            black_box(outside);
            s.unrelated += 1;
        }
        let epoch = u64::from(stream == "abrupt" && i >= 512);
        let w = World {
            seed: d.seed,
            i,
            stream,
        };
        let now = Instant::now();
        let (selected, log) = black_box(cache.choose(&rs, t, u, &history, epoch));
        let out = black_box(selected.map(|j| w.execute(rs[j], t)).unwrap_or_default());
        let ns = now.elapsed().as_nanos() as f64;
        if i == 0 {
            first = ns
        }
        total += ns;
        if let Some(ref mut before) = control {
            s.unnecessary +=
                usize::from(before.choose(&rs, t, u, &history, epoch) != (selected, log));
        }
        let reference = rank(&rs, t, u, &history, Method::Shared);
        if selected != reference.selected {
            s.differences += 1
        } else if stream == "abrupt" && i >= 512 && s.delay.is_none() {
            s.delay = Some(i - 512)
        }
        if mode != Mode::Adaptive {
            assert_eq!(selected, reference.selected)
        }
        if let Some(j) = selected {
            s.unsafe_count += usize::from(!allowed(rs[j], t, u));
            assert_eq!(s.unsafe_count, 0);
        }
        s.utility += out.value(u);
        match out.decision {
            Some(true) => s.correct += 1,
            Some(false) => s.wrong += 1,
            None => s.abstain += 1,
        }
        s.candidates += log.candidates;
        s.admitted += log.admitted;
        s.structural_hits += log.structural_hits;
        s.score_hits += log.score_hits;
        s.plans += log.plans;
        s.replans += log.replans;
        s.changed += log.changed;
        s.refreshed += log.refreshed;
        s.evictions += log.evictions;
        s.misses += log.misses;
        s.deferred += log.deferred;
        s.epochs += log.epochs;
        // An unrelated event can coincide with a different task last seen before a real
        // change. Compare with an identical scoped lookup, not the previous request.
        s.bytes = s.bytes.max(if mode == Mode::Fresh {
            size_of::<Ranking>()
                + reference.candidates.capacity() * size_of::<Result<Estimate, Block>>()
        } else {
            cache.bytes()
        });
        if feedback != 0 && (i + 1).is_multiple_of(feedback) {
            for (&r, e) in rs.iter().zip(reference.candidates) {
                assert_eq!(e.is_ok(), allowed(r, t, u));
                if e.is_ok() {
                    let o = w.execute(r, t);
                    if let Some(ticket) = history.observe(
                        Key::new(r, t, u, Method::Shared),
                        o.decision.is_some(),
                        o.fb,
                        o.ticks,
                    ) {
                        history.resolve(ticket, o.decision);
                    }
                }
            }
        }
    }
    (s, [total / 1024., first, (total - first) / 1023.])
}
pub fn run(seed: u64, name: &str, n: usize, depth: u8) -> serde_json::Value {
    let d = Design {
        seed,
        name,
        n,
        depth,
    };
    let mut rows = serde_json::Map::new();
    for mode in [
        Mode::Fresh,
        Mode::Exact,
        Mode::Structure,
        Mode::Incremental,
        Mode::Adaptive,
    ] {
        let (stats, _) = replay(&d, mode);
        let ns = [(); 3].map(|_| {
            let (check, ns) = replay(&d, mode);
            assert_eq!(stats, check);
            ns
        });
        rows.insert(
            format!("{mode:?}"),
            serde_json::json!({"metrics":stats,"ns":ns}),
        );
    }
    rows.into()
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn adversarial() {
        for mode in [
            Mode::Exact,
            Mode::Structure,
            Mode::Incremental,
            Mode::Adaptive,
        ] {
            let mut cache = Cache::new(mode, 2);
            let mut h = History::new(32);
            let mut rs: Vec<_> = (0..8).map(route).collect();
            for i in 0..256 {
                let (t, u) = task(32101, i / 17, "stationary");
                mutate(&mut rs, 8, i);
                let (chosen, _) = cache.choose(&rs, t, u, &h, 0);
                assert_eq!(chosen, rank(&rs, t, u, &h, Method::Shared).selected);
                let (_, log) = cache.choose(&rs, t, u, &h, 0);
                assert_eq!(log.structural_hits, rs.len());
                if let Some(j) = chosen {
                    let ticket = h
                        .observe(Key::new(rs[j], t, u, Method::Shared), true, false, 3)
                        .unwrap();
                    h.resolve(ticket, Some(false));
                }
                let (next, trace) = cache.choose(&rs, t, u, &h, 1);
                assert_eq!(trace.epochs, 1);
                assert_eq!(next, rank(&rs, t, u, &h, Method::Shared).selected);
            }
        }
    }
    #[test]
    fn formerly_blocked() {
        let (t, mut u) = task(32101, 0, "stationary");
        let mut rs = [route(7)];
        let h = History::new(8);
        let mut c = Cache::new(Mode::Incremental, 1);
        assert_eq!(c.choose(&rs, t, u, &h, 0).0, None);
        rs[0].workspace = 1;
        assert_eq!(c.choose(&rs, t, u, &h, 0).0, Some(0));
        u.workspace = 0;
        let (choice, trace) = c.choose(&rs, t, u, &h, 0);
        assert_eq!(choice, None);
        assert_eq!(trace.evictions, 1);
    }
}
