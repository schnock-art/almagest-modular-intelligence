use crate::world::draw;
use ami::shortcut::{Op::*, *};
use serde_json::{Value, json};
use std::collections::VecDeque;
const SLOTS: [usize; 6] = [0, 1, 1, 2, 1, 3];
#[derive(Clone, Copy)]
struct Observation {
    k: u8,
    tap: bool,
    feedback: Option<bool>,
}
fn body(layout: usize, k: u8) -> Path {
    match layout {
        0 | 2 => vec![R, F, A(k), A(3)],
        1 => vec![R, R, A(k), A(3)],
        3 => vec![R, A(k + 3)],
        _ => vec![A(k + 3)],
    }
}
fn processing(layout: usize, tap: bool) -> u32 {
    let p = body(layout, 1);
    ticks(&p)
        + if layout == 2 { 1 } else { p.len() as u32 }
        + if tap && layout >= 4 { 56 } else { 0 }
        + if layout == 5 { 2 } else { 0 }
}
fn transition(last: (usize, u8), layout: usize, k: u8) -> u32 {
    if layout >= 3 && last != (layout, k) {
        12
    } else {
        0
    }
}
fn penalty(work: u32, limit: u32) -> u32 {
    work + work.saturating_sub(limit)
}
fn predict(
    history: &VecDeque<Observation>,
    layout: usize,
    limit: u32,
    error: u32,
    mut prior: (usize, u8),
) -> f64 {
    let labels: Vec<_> = history.iter().filter_map(|e| e.feedback).collect();
    let risk = if layout >= 3 {
        (1 + labels.iter().filter(|&&v| v).count()) as f64 / (2 + labels.len()) as f64
    } else {
        0.
    };
    let mut sum = 0.;
    for o in history {
        let work = processing(layout, o.tap)
            + transition(prior, layout, o.k)
            + u32::from(o.feedback.is_some());
        let normal = penalty(work, limit) as f64;
        let adverse = if layout == 5 || o.feedback.is_some() {
            penalty(work + 62, limit) as f64
        } else {
            normal + error as f64
        };
        sum += normal + risk * (adverse - normal) + SLOTS[layout] as f64;
        prior = (layout, o.k);
    }
    sum
}
fn replay(seed: u64, profile: [usize; 7], mode: &str, start: usize, reverse: bool) -> Value {
    let [diversity, fault, rate, demand, memory, limit, error] = profile;
    let mut history = VecDeque::new();
    let mut layout = start;
    let mut prior = (start, 0);
    let mut occupancy = [0usize; 6];
    let (mut loss, mut errors, mut changes, mut taps, mut fallback, mut trial_cost) =
        (0u64, 0, 0, 0, 0, 0);
    let mut options: Vec<_> = (0..6).filter(|&l| SLOTS[l] <= memory).collect();
    if reverse {
        options.reverse()
    }
    for i in 0..512 {
        let rnd = |j| draw(seed, i, j);
        let k = 1 + (rnd(1) % diversity) as u8;
        let x = (rnd(0) % 181) as u16;
        let tap = rnd(4) % 100 < demand;
        layout = match mode {
            "flat" => 0,
            "shared" => 1,
            "redundant" => 5,
            "merged" => 4,
            "partial" => 3,
            "random" => rnd(5) % 6,
            "greedy" => *options.iter().min_by_key(|&&l| processing(l, tap)).unwrap(),
            "adaptive" if i > 0 && i % 16 == 0 => {
                trial_cost += options.len() * history.len();
                options
                    .iter()
                    .map(|&l| (l, predict(&history, l, limit as u32, error as u32, prior)))
                    .min_by(|a, b| a.1.total_cmp(&b.1))
                    .unwrap()
                    .0
            }
            _ => layout,
        };
        if SLOTS[layout] > memory {
            layout = 0
        }
        occupancy[layout] += 1;
        changes += usize::from(layout != prior.0);
        let observed = rnd(3) % 100 < rate;
        let broken = rnd(2) % 100 < fault;
        let mut work = processing(layout, tap) + transition(prior, layout, k) + u32::from(observed);
        let q = body(layout, k);
        let mut actual = execute(&q, x).unwrap();
        if tap {
            let mid = if layout >= 4 {
                taps += 1;
                execute(&[R, F], x)
            } else if layout == 3 {
                execute(&q[..1], x)
            } else {
                execute(&q[..2], x)
            };
            assert_eq!(mid, Some(x as u8));
        }
        if layout >= 3 && broken {
            actual = (actual + 1) % 181;
            if layout == 5 || observed {
                work += 62;
                actual = execute(&body(0, k), x).unwrap();
                fallback += 1
            }
        }
        let wrong = actual != execute(&body(0, k), x).unwrap();
        errors += usize::from(wrong);
        loss += u64::from(penalty(work, limit as u32))
            + (SLOTS[layout] + usize::from(wrong) * error) as u64;
        if history.len() == 32 {
            history.pop_front();
        }
        history.push_back(Observation {
            k,
            tap,
            feedback: observed.then_some(broken),
        });
        prior = (layout, k);
    }
    json!({"loss":loss,"errors":errors,"changes":changes,"occupancy":occupancy,"reconstructed":taps,"fallback":fallback,"evaluated":trial_cost})
}
pub fn run(seed: u64) -> Value {
    let mut rows = json!({});
    for (name, p) in [
        ("stable", [1, 0, 0, 0, 3, 80, 50]),
        ("diverse", [16, 1, 10, 10, 2, 40, 80]),
        ("fault", [2, 40, 10, 20, 3, 80, 300]),
        ("protected", [2, 20, 5, 90, 2, 80, 400]),
        ("scarce", [4, 10, 25, 50, 1, 40, 100]),
        ("unfamiliar", [7, 25, 50, 60, 3, 60, 200]),
    ] {
        for mode in [
            "flat",
            "merged",
            "partial",
            "random",
            "greedy",
            "adaptive",
            "shared",
            "redundant",
        ] {
            let mut cells = vec![];
            for start in [0, 4] {
                for reverse in [false, true] {
                    cells.push(replay(seed, p, mode, start, reverse))
                }
            }
            rows[name][mode] = json!(cells);
        }
    }
    rows
}
