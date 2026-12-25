mod history;
mod individual;
mod population;
#[path = "../study/world.rs"]
#[allow(dead_code)]
mod world;
use ami::shortcut::{Op::*, execute};
use serde_json::{Value, json};
use std::time::Instant;
use world::draw;
type Library = Vec<usize>;

fn apply(k: usize, x: usize, fast: bool) -> usize {
    let code = [R, F, A(k as u8)];
    execute(&code[if fast { 2 } else { 0 }..], x as u16).unwrap() as usize
}
fn insert(lib: &mut Library, k: usize, cap: usize, lru: bool) -> usize {
    if let Some(i) = lib.iter().position(|&v| v == k) {
        if lru {
            lib.remove(i);
            lib.push(k);
        }
        return 0;
    }
    let evict = lib.len() == cap;
    if evict {
        lib.remove(0);
    }
    lib.push(k);
    24 + usize::from(evict)
}
fn run(stage: &str, seed: u64) -> Value {
    match stage {
        "m3.6.0" => individual::structure(seed),
        "m3.6.1" => individual::monitor(seed, false),
        "m3.6.2" => individual::control(seed, false),
        "m3.6.3" => individual::repair(seed),
        "m3.6.4" => history::order(seed),
        "m3.6.5" => history::transfer(seed),
        "m3.6-controls" => population::matched(seed),
        _ => population::run(stage, seed),
    }
}
fn main() {
    let args: Vec<_> = std::env::args().collect();
    let seed = args[2].parse().unwrap();
    let start = Instant::now();
    let rows = run(&args[1], seed);
    println!(
        "{}",
        json!({"seed":seed,"rows":rows,"ns":start.elapsed().as_nanos() as u64})
    );
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn mapping() {
        for x in 0..181 {
            for k in 1..=12 {
                assert_eq!(apply(k, x, true), apply(k, x, false));
            }
        }
    }
    #[test]
    fn replacement() {
        let mut l = vec![1, 2];
        assert_eq!(insert(&mut l, 1, 2, true), 0);
        assert_eq!(insert(&mut l, 3, 2, false), 25);
        assert_eq!(l, [1, 3]);
    }
}
