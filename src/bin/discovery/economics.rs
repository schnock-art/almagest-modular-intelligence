use crate::{
    graphs::{graph, pick},
    world::draw,
};
use ami::shortcut::*;
use serde::Serialize;
use serde_json::{Value, json};

struct Entry {
    winner: Proposal,
    e: Economy,
    active: bool,
}
#[derive(Default, Serialize)]
struct Stats {
    cost: u32,
    discovery: u32,
    validation: u32,
    construction: u32,
    storage: u32,
    monitor: u32,
    rejected: u32,
    missed: u32,
    violations: u32,
    adoptions: u32,
    suspensions: u32,
    break_even: Option<usize>,
    forecast: i64,
    realized: i64,
    comparison_count: u32,
}
fn replay(seed: u64, env: &str, n: usize, mode: Option<Sampling>) -> Stats {
    let mut s = Stats::default();
    let paths: Vec<_> = (0..6).map(|j| graph(seed, j)).collect();
    let mut book: [Option<Entry>; 6] = std::array::from_fn(|_| None);
    let mut calls = [0; 6];
    let mut base = 0;
    for i in 0..n {
        if i.is_multiple_of(16) && mode.is_some() {
            for j in 0..6 {
                let old = ticks(&paths[j]);
                if calls[j] > 0 && book[j].is_none() {
                    let search = propose(&paths[j], true);
                    let (d, c, v) = setup(&search);
                    s.discovery += d;
                    s.cost += d;
                    let winner = search.best().clone();
                    let e = Economy {
                        expected: calls[j] * 8,
                        ..Economy::default()
                    };
                    let gain = e.projected(old, ticks(&winner.path), d + c + v + calls[j]);
                    let active = gain > 0 && proof(&paths[j], &winner);
                    if active {
                        s.construction += c;
                        s.validation += v;
                        s.cost += c + v;
                        s.adoptions += 1;
                        s.forecast += gain
                    } else {
                        s.rejected += d + calls[j]
                    }
                    book[j] = Some(Entry { winner, e, active });
                }
                if let Some(record) = &mut book[j] {
                    record.e.expected = calls[j] * 8;
                    if record.active && old < ticks(&record.winner.path) + record.e.toll + 1 {
                        record.active = false;
                        s.suspensions += 1;
                    }
                    s.storage += 1;
                    s.cost += 1;
                }
            }
            calls.fill(0);
        }
        let j = match env {
            "hot" => 5,
            "thin" => 3,
            "none" => 2,
            "mixture" => pick(seed, i),
            "reversal" if i >= n / 2 => 2,
            _ => 1,
        };
        let x = (draw(seed, i, 0) % 181) as u16;
        let old = ticks(&paths[j]);
        base += old;
        calls[j] += 1;
        if mode.is_some() {
            s.discovery += 1;
            s.cost += 1
        }
        let y = if let Some(r) = &mut book[j]
            && r.active
        {
            let alt = ticks(&r.winner.path);
            let toll = if env == "price" && i >= n / 2 { 100 } else { 0 };
            s.cost += alt + toll + 1;
            let y = execute(&r.winner.path, x);
            if r.e.sample(mode.unwrap(), i, old, alt) {
                s.monitor += old;
                s.cost += old;
                s.comparison_count += 1;
                r.e.toll = toll;
                assert_eq!(y, execute(&paths[j], x));
            } else {
                s.missed += (alt + toll + 1).saturating_sub(old)
            }
            y
        } else {
            s.cost += old;
            execute(&paths[j], x)
        };
        s.violations += u32::from(y != execute(&paths[j], x));
        if s.cost < base && s.break_even.is_none() {
            s.break_even = Some(i + 1)
        }
    }
    s.realized = base as i64 - s.cost as i64;
    s
}
pub fn run(seed: u64) -> Value {
    use Sampling::*;
    let mut rows = json!({});
    for env in ["hot", "thin", "none", "mixture", "reversal", "price"] {
        for n in [20, 128, 512] {
            let k = format!("{env}/{n}");
            rows[&k]["original"] = json!(replay(seed, env, n, Option::None));
            for mode in [None, All, Fixed, Uncertain, Information] {
                rows[&k][format!("{mode:?}")] = json!(replay(seed, env, n, Some(mode)));
            }
        }
    }
    rows
}
