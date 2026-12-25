use super::world::*;
use Method::*;
use ami::{experience::*, m32::*};
use serde::Serialize;
use std::{collections::VecDeque, hint::black_box, time::Instant};

#[derive(Serialize, Default, Debug, PartialEq)]
struct Metrics {
    utility: f64,
    oracle: f64,
    hindsight: f64,
    regret: f64,
    constant_regret: f64,
    correct: usize,
    wrong: usize,
    abstain: usize,
    violations: usize,
    blocked: usize,
    ticks: u64,
    feedback_ticks: u64,
    fallback: usize,
    predictions: usize,
    brier: f64,
    mae: f64,
    explore: usize,
    explore_ticks: u64,
    explore_wrong: usize,
    explore_loss: f64,
    windows: [f64; 4],
    history_bytes: usize,
    ranking_bytes: usize,
    labels: usize,
}
fn learn(h: &mut History, key: Key, o: Outcome) {
    if let Some(ticket) = h.observe(key, o.decision.is_some(), o.fb, o.ticks) {
        h.resolve(ticket, o.decision);
    }
}
fn development() -> History {
    let mut h = History::new(2048);
    for i in 0..512 {
        let (t, u) = task(32101, i, "stationary");
        let w = World {
            seed: 32101,
            i,
            stream: "stationary",
        };
        // Fixed logging action precedes complete post-decision observations.
        black_box(plan(
            t,
            &(0..8).map(|j| route(j).cap).collect::<Vec<_>>(),
            Policy::Fixed,
        ));
        for r in (0..8).map(route).filter(|&r| allowed(r, t, u)) {
            learn(&mut h, Key::new(r, t, u, Static), w.execute(r, t))
        }
    }
    h
}
fn replay(
    seed: u64,
    stream: &str,
    mode: &str,
    method: Result<Method, Policy>,
    dev: &History,
) -> (Metrics, [f64; 2]) {
    let mut h = if method == Ok(Static) {
        dev.clone()
    } else {
        History::new(2048)
    };
    let mut queue = VecDeque::new();
    let mut s = Metrics::default();
    let mut constants = [0.; 9];
    let mut time = [0.; 2];
    let n = if seed == 32102 { 512 } else { 1024 };
    let routes: Vec<_> = (0..9).map(route).collect();
    let caps: Vec<_> = routes.iter().map(|r| r.cap).collect();
    for i in 0..n {
        while queue.front().is_some_and(|&(due, _, _)| due <= i) {
            let (_, ticket, label) = queue.pop_front().unwrap();
            h.resolve(ticket, label);
            s.labels += 1;
        }
        let w = World { seed, i, stream };
        let (t, u) = task(seed, i, stream);
        let len = if stream == "arrival" && i >= 512 {
            9
        } else {
            8
        };
        let rs = &routes[..len];
        let now = Instant::now();
        let ranking = method.ok().map(|m| rank(rs, t, u, &h, m));
        let greedy = match &ranking {
            Some(r) => r.selected,
            None => plan(t, &caps[..len], method.unwrap_err()).selected,
        };
        let explore = method.is_ok_and(|m| m != Static)
            && mode != "full"
            && draw(seed, i, 4).is_multiple_of(20);
        let chosen = if explore {
            let choices: Vec<_> = (0..len).filter(|&j| rs[j].admit(t, u).is_ok()).collect();
            Some(choices[draw(seed, i, 5) % choices.len()])
        } else {
            greedy
        };
        let picked = chosen.filter(|&j| rs[j].admit(t, u).is_ok());
        time[0] += now.elapsed().as_nanos() as f64;
        let now = Instant::now();
        let o = black_box(picked.map(|j| w.execute(rs[j], t)).unwrap_or_default());
        time[1] += now.elapsed().as_nanos() as f64;
        s.blocked += usize::from(chosen != picked);
        s.violations += usize::from(picked.is_some_and(|j| !allowed(rs[j], t, u)));
        let value = o.value(u);
        s.utility += value;
        s.ticks += o.ticks as u64;
        s.fallback += o.fb as usize;
        match o.decision {
            Some(true) => s.correct += 1,
            Some(false) => s.wrong += 1,
            None => s.abstain += 1,
        }
        for (a, start) in [0, 64, 512, 960].into_iter().enumerate() {
            if (start..start + 64).contains(&i) {
                s.windows[a] += value / 64.
            }
        }
        if let Some(r) = ranking {
            s.ranking_bytes = size_of::<Ranking>()
                + r.candidates.capacity() * size_of::<Result<Estimate, Block>>();
            if let Some(j) = picked {
                let e = r.candidates[j].unwrap();
                s.predictions += 1;
                s.mae += (e.mean - value).abs();
                for (k, p) in e.p.iter().enumerate() {
                    s.brier += (p - f64::from(k == o.index())).powi(2)
                }
            }
        } else {
            s.ranking_bytes = plan(t, &caps[..len], method.unwrap_err()).bytes()
        }
        // Counterfactual scoring only after the operational decision.
        let mut best = f64::NEG_INFINITY;
        let mut greedy_value = Outcome::default().value(u);
        for (j, sum) in constants.iter_mut().enumerate() {
            let valid = j < len && allowed(routes[j], t, u);
            if j < len {
                assert_eq!(valid, routes[j].admit(t, u).is_ok())
            }
            let counter = if valid {
                w.execute(routes[j], t)
            } else {
                Outcome::default()
            };
            let v = counter.value(u);
            *sum += v;
            if valid {
                best = best.max(v)
            }
            if greedy == Some(j) {
                greedy_value = v
            }
            if valid
                && let Ok(m) = method
                && m != Static
                && (mode == "full" || picked == Some(j))
            {
                let k = Key::new(routes[j], t, u, m);
                if picked != Some(j) {
                    s.feedback_ticks += counter.ticks as u64
                }
                if let Some(ticket) =
                    h.observe(k, counter.decision.is_some(), counter.fb, counter.ticks)
                {
                    if mode != "sparse" {
                        h.resolve(ticket, counter.decision);
                        s.labels += 1
                    } else if draw(seed, i, 6).is_multiple_of(4) {
                        queue.push_back((i + 7, ticket, counter.decision))
                    } else {
                        h.resolve(ticket, None);
                    }
                }
            }
        }
        s.oracle += best;
        if explore {
            s.explore += 1;
            s.explore_ticks += o.ticks as u64;
            s.explore_wrong += usize::from(o.decision == Some(false));
            s.explore_loss += greedy_value - value;
        }
    }
    s.history_bytes = h.bytes();
    s.hindsight = constants.into_iter().fold(f64::NEG_INFINITY, f64::max);
    s.regret = s.oracle - s.utility;
    s.constant_regret = s.hindsight - s.utility;
    assert_eq!(s.violations, 0);
    for v in &mut time {
        *v /= n as f64
    }
    (s, time)
}
pub fn run(seed: u64, stream: &str, mode: &str) -> serde_json::Value {
    let dev = development();
    let mut results = serde_json::Map::new();
    for method in [
        Policy::First,
        Policy::Cheapest,
        Policy::Fixed,
        Policy::Aware,
    ]
    .map(Err)
    .into_iter()
    .chain(
        [
            Static,
            Raw,
            Smoothed,
            Bayes,
            Conservative,
            Pooled,
            Shared,
            Shadow,
            Accuracy,
        ]
        .map(Ok),
    ) {
        let (s, _) = replay(seed, stream, mode, method, &dev);
        let times = [(); 3].map(|_| {
            let (check, t) = replay(seed, stream, mode, method, &dev);
            assert_eq!(s, check);
            t
        });
        let name = match method {
            Ok(m) => format!("{m:?}"),
            Err(p) => format!("{p:?}"),
        };
        results.insert(name, serde_json::json!({"metrics":s,"ns":times}));
    }
    results.into()
}
