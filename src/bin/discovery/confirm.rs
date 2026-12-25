use crate::world::{draw, route, task};
use ami::{experience::*, m32::Domain};
use serde_json::{Value, json};
use std::collections::VecDeque;

fn replay(seed: u64, env: &str, mode: &str, name: &str) -> Value {
    let method = match name {
        "pooled" => Method::Pooled,
        "task" => Method::Bayes,
        "conservative" => Method::Conservative,
        _ => Method::Shared,
    };
    let mut h = History::new(256);
    let mut pending = VecDeque::new();
    let rs = [route(0), route(2), route(3)];
    let mut windows = [0.; 3];
    let (mut net, mut gross, mut samples, mut sum, mut sq) = (0., 0., 0., 0., 0.);
    let (mut labels, mut extra, mut wrong, mut abstain, mut violations) = (0, 0, 0, 0, 0);
    for i in 0..768 {
        while pending.front().is_some_and(|&(due, _, _)| due <= i) {
            let (_, ticket, y) = pending.pop_front().unwrap();
            h.resolve(ticket, y);
        }
        let rnd = |k| draw(seed, i, k);
        let (mut t, mut u) = task(seed, i, "stationary");
        t.threshold = [20, 70, 120, 160][rnd(1) % 4];
        t.budget = Some(20);
        u.latency = 20;
        u.coverage = 0;
        let mut context = t;
        if name == "partition" {
            context.domain = if rnd(12) % 2 == 0 {
                Domain::A
            } else {
                Domain::B
            }
        }
        let ranking = rank(&rs, context, u, &h, method);
        let selected = if name == "fixed" {
            1
        } else if mode != "full" && rnd(4) % 20 == 0 {
            rnd(5) % 3
        } else {
            ranking.selected.unwrap()
        };
        violations += usize::from(rs[selected].admit(t, u).is_err());
        let e = ranking.candidates[selected].unwrap();
        samples += e.evidence.attempts as f64;
        sum += e.p[0];
        sq += e.p[0] * e.p[0];
        let threshold = t.threshold as i32;
        let x = if env == "tail" {
            threshold + (rnd(0) % 17) as i32 - 8
        } else {
            (rnd(0) % 181) as i32
        };
        let reverse = (t.domain == Domain::B) ^ (env == "shift" && i >= 384);
        let rates = match env {
            "homogeneous" => [6, 0, 4],
            "tail" => [18, 0, 8],
            _ if reverse => [65, 0, 0],
            _ => [0, 0, 65],
        };
        let mut value = 0.;
        for (j, r) in rs.iter().enumerate() {
            if j != selected && (mode != "full" || name == "fixed") {
                continue;
            }
            let y = if rnd(8 + r.cap.primary.source as usize) % 100 < rates[j] {
                180 - x
            } else {
                x
            };
            let margin = if j == 2 { 4 } else { 0 };
            let label = if y + margin < threshold {
                Some(x < threshold)
            } else if y - margin >= threshold {
                Some(x >= threshold)
            } else {
                None
            };
            let ticks = r.cap.chain(t).0.unwrap();
            if j == selected {
                let mut p = [0.; 3];
                p[match label {
                    Some(true) => 0,
                    Some(false) => {
                        wrong += 1;
                        1
                    }
                    None => {
                        abstain += 1;
                        2
                    }
                }] = 1.;
                let payoff = u.value(p, ticks as f64);
                gross += payoff;
                value += payoff;
            } else {
                extra += ticks;
                value -= 0.2 * ticks as f64
            }
            if name != "fixed"
                && let Some(ticket) = h.observe(
                    Key::new(*r, context, u, method),
                    label.is_some(),
                    false,
                    ticks,
                )
            {
                if mode.starts_with("sparse") && rnd(6) % 4 != 0 {
                    h.resolve(ticket, None);
                } else {
                    value -= 0.25;
                    labels += 1;
                    if mode.ends_with("delay") {
                        pending.push_back((i + 12, ticket, label))
                    } else {
                        h.resolve(ticket, label);
                    }
                }
            }
        }
        net += value;
        for (k, start) in [0, 384, 704].into_iter().enumerate() {
            if (start..start + 64).contains(&i) {
                windows[k] += value / 64.
            }
        }
    }
    json!({"net":net/768.,"gross":gross/768.,"extra":extra,"labels":labels,"attempts":samples/768.,
 "variance":sq/768.-(sum/768.).powi(2),"windows":windows,"wrong":wrong,"abstain":abstain,"violations":violations})
}
pub fn run(seed: u64) -> Value {
    let mut out = json!({});
    for env in ["homogeneous", "specialist", "shift", "tail"] {
        for mode in ["full", "selected", "sparse", "delay", "sparse-delay"] {
            for name in [
                "pooled",
                "shared",
                "fixed",
                "partition",
                "task",
                "conservative",
            ] {
                out[format!("{env}/{mode}")][name] = replay(seed, env, mode, name);
            }
        }
    }
    out
}
