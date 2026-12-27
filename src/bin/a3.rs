//! Release-only JSON line worker. No history labels or evaluation oracles.
use ami::transfer::{Bank, Method, Problem, Source};
use serde_json::{Value, json};
use std::{
    hint::black_box,
    io::{self, Write},
    time::Instant,
};

fn main() {
    assert!(!black_box(cfg!(debug_assertions)));
    let mut bank = Bank::new();
    let mut vault = std::collections::BTreeMap::new();
    for line in io::stdin().lines().map_while(Result::ok) {
        let (cmd, data): (String, Value) = serde_json::from_str(&line).unwrap();
        let reply = match cmd.as_str() {
            "source" => {
                let rows: Vec<Source> = serde_json::from_value(data).unwrap();
                let start = Instant::now();
                bank = Bank::new();
                let mut answers = vec![];
                for s in rows {
                    if s.example.revision == 1 {
                        answers.push(Some(bank.acquire(&s).unwrap()));
                    } else {
                        bank.reject(&s).unwrap();
                        answers.push(None);
                    }
                }
                let ns = start.elapsed().as_nanos();
                json!({"answers":answers,"ns":ns,"stats":bank.stats()})
            }
            "limit" => {
                let (bytes, ns) = serde_json::from_value(data).unwrap();
                bank = bank.limited(bytes, ns);
                json!(bank.stats())
            }
            "save" => {
                let data_key = data.as_u64().unwrap();
                let start = Instant::now();
                let blob = bank.snapshot();
                let bytes = blob.len();
                vault.insert(data_key, blob);
                json!([bytes, start.elapsed().as_nanos()])
            }
            "load" => {
                let start = Instant::now();
                bank = Bank::load(&vault[&data.as_u64().unwrap()]).unwrap();
                json!(start.elapsed().as_nanos())
            }
            "evaluate" => {
                let (how, targets): (Method, Vec<Problem>) = serde_json::from_value(data).unwrap();
                let start = Instant::now();
                let out: Vec<_> = targets.iter().map(|p| bank.solve(p, how)).collect();
                json!([start.elapsed().as_nanos(), out])
            }
            "direct" => {
                let (targets, n): (Vec<Problem>, usize) = serde_json::from_value(data).unwrap();
                let start = Instant::now();
                let mut check = 0;
                for i in 0..n {
                    check += usize::from(
                        ami::transfer::direct(black_box(&targets[i % targets.len()])).unwrap(),
                    );
                }
                json!([start.elapsed().as_nanos(), check])
            }
            "bench" => {
                let (how, targets, n): (Method, Vec<Problem>, usize) =
                    serde_json::from_value(data).unwrap();
                let start = Instant::now();
                let mut check = 0;
                for i in 0..n {
                    let r = bank
                        .solve(black_box(&targets[i % targets.len()]), how)
                        .unwrap();
                    check += usize::from(r.answer == ami::a1::Truth::True);
                    black_box(r);
                }
                json!([start.elapsed().as_nanos(), check])
            }
            "scale" => {
                let (s, d, n): (Source, Source, usize) = serde_json::from_value(data).unwrap();
                let start = Instant::now();
                bank = Bank::new();
                for i in 0..n {
                    let mut r = if i % 1000 == 0 { s.clone() } else { d.clone() };
                    if i % 5 == 1 {
                        r.example.links = s.example.links.clone();
                        r.example.ports = s.example.ports.clone();
                        r.example.revision = 0;
                    }
                    r.id = format!("{i:08}");
                    r.example.evidence = format!("group-{}", i / 2);
                    if i % 1000 == 0 {
                        bank.acquire(&r).unwrap();
                    } else {
                        bank.reject(&r).unwrap();
                    }
                }
                json!([
                    start.elapsed().as_nanos(),
                    bank.stats(),
                    bank.snapshot().len()
                ])
            }
            _ => panic!("unknown experiment"),
        };
        println!("{reply}");
        io::stdout().flush().unwrap();
    }
}
