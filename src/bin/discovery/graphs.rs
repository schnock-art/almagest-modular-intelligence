use crate::world::draw;
use ami::shortcut::{Op::*, *};
use serde_json::{Value, json};
use std::{hint::black_box, time::Instant};
pub fn graph(seed: u64, j: usize) -> Path {
    let k = A(1 + (draw(seed, 0, 20 + j) % 80) as u8);
    match j {
        0 => vec![I, U, D, M, M, R, k],
        1 => vec![R, F, k, A(3)],
        2 => vec![k],
        3 => vec![M, k, M],
        4 => vec![U, D, R, k],
        _ => vec![F, F, F, F, k],
    }
}
pub fn pick(seed: u64, i: usize) -> usize {
    match draw(seed, i, 1) % 16 {
        0..=6 => 0,
        7..=10 => 1,
        11..=12 => 2,
        13 => 3,
        14 => 4,
        _ => 5,
    }
}
pub fn event(path: &[Op], x: u16, revision: u64) -> Event {
    let now = Instant::now();
    let output = execute(path, x);
    let ns = now.elapsed().as_nanos() as u64;
    Event {
        path: path.to_vec(),
        revision,
        input: x,
        output,
        ns,
        fallback: false,
        correct: output.and_then(|y| {
            let c = decision(y, 90, 2);
            (c != 0).then_some((c == 1) == (y < 90))
        }),
    }
}
pub fn trace(seed: u64) -> Value {
    let paths: Vec<_> = (0..6).map(|j| graph(seed, j)).collect();
    let req: Vec<_> = (0..256)
        .map(|i| {
            let j = pick(seed, i);
            (j, (draw(seed, i, 0) % if j == 4 { 4 } else { 181 }) as u16)
        })
        .collect();
    let now = Instant::now();
    for &(j, x) in &req {
        black_box(execute(&paths[j], x));
    }
    let plain = now.elapsed().as_nanos() as u64;
    let mut tr = Trace::default();
    let now = Instant::now();
    for &(j, x) in &req {
        tr.record(event(&paths[j], x, 1))
    }
    let collect = now.elapsed().as_nanos() as u64;
    let now = Instant::now();
    let mut rows = tr.rank();
    let scan = now.elapsed().as_nanos() as u64;
    let mut future = [0; 6];
    for i in 256..512 {
        let mut j = pick(seed, i);
        if seed <= 33102 && j == 0 {
            j = 2
        }
        future[j] += ticks(&paths[j]);
    }
    let leader = future.iter().max().unwrap();
    let correct =
        |r: &Opportunity| future[paths.iter().position(|p| p == &r.path).unwrap()] == *leader;
    let false_hits = rows
        .iter()
        .filter(|r| r.score > 0. && future[paths.iter().position(|p| p == &r.path).unwrap()] == 0)
        .count();
    let path_ns: Vec<_> = rows.iter_mut().map(|r| std::mem::take(&mut r.ns)).collect();
    json!({"top":correct(&rows[0]),"frequency":correct(rows.iter().max_by_key(|r|r.calls).unwrap()),
 "expensive":correct(rows.iter().max_by_key(|r|ticks(&r.path)).unwrap()),"false":false_hits,
 "bytes":tr.bytes(),"rows":rows,"timing":{"plain":plain,"collect":collect,"scan":scan,"path":path_ns}})
}
