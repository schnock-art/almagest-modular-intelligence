//! Opt-in R1 measurement worker. Service labels remain in the Python evaluator.
use ami::memory::*;
use serde::Deserialize;
use serde_json::{Value, json};
use std::{
    collections::VecDeque,
    hint::black_box,
    io::{self, Write},
    time::Instant,
};

const NS: Space = Space::Confirmatory;
const CAP: usize = 4;
#[derive(Deserialize)]
struct Step {
    work: String,
    rev: String,
    host: String,
    demand: u64,
    setup: u64,
    probe: [u64; 2],
    repeats: [[u64; 2]; 3],
    valid: bool,
}
impl Step {
    fn scope(&self) -> Scope {
        Scope {
            workload: self.work.clone(),
            implementation: self.rev.clone(),
            hardware: self.host.clone(),
            frame: "queue".into(),
            units: "ns".into(),
        }
    }
}
fn profitable(base: u64, alt: u64, count: u64, setup: u64) -> bool {
    base.saturating_sub(alt).saturating_mul(count) > setup
}
fn make(id: String, scope: Scope, t: u64, ttl: u64, data: Experience, cost: u64) -> Record {
    Record {
        id,
        scope,
        source: format!("trial-{t}"),
        observed: t,
        created: t,
        expires: t + ttl,
        cost_ns: cost,
        data,
        dependencies: Default::default(),
    }
}
fn trial(step: &Step, mode: &str) -> (Experience, bool, u64) {
    let [base, alt] = step.probe;
    let accept = step.valid && profitable(base, alt, step.demand, step.setup);
    let reason = if !step.valid {
        "protected"
    } else if accept {
        "pays"
    } else if alt >= base {
        "slower"
    } else {
        "setup"
    };
    let data = if matches!(
        mode,
        "summary" | "full" | "bounded" | "fifo" | "lru" | "expiry"
    ) {
        Experience::Trial {
            accept,
            baseline: base,
            alternative: alt,
            demand: step.demand,
            setup: step.setup,
            validated: step.valid,
            reason: reason.into(),
            history: if mode == "full" {
                step.repeats.to_vec()
            } else {
                vec![]
            },
        }
    } else {
        Experience::Decision { accept }
    };
    (data, accept, step.repeats.iter().flatten().sum())
}
fn replay(steps: &[Step], mode: &str) -> Value {
    let start = Instant::now();
    let mut store = Store::new(NS, CAP, 4096);
    let mut order: VecDeque<String> = VecDeque::new();
    let mut log = Vec::new();
    let mut peak = 0;
    let mut restart = 0;
    for (i, step) in steps.iter().enumerate() {
        let t = i as u64;
        if i == 12 && store.stats()[0] > 0 {
            let before = Instant::now();
            store = Store::restore(NS, &store.snapshot()).unwrap();
            restart = before.elapsed().as_nanos();
        }
        let mut scope = step.scope();
        let id = match mode {
            "decision" => "previous".to_string(),
            "identity" => step.work.clone(),
            "exact" => format!(
                "{}:{}:{}:{}:{}",
                step.work, step.rev, step.host, step.setup, step.demand
            ),
            _ => format!("{}:{}:{}", step.work, step.rev, step.host),
        };
        if matches!(mode, "decision" | "identity") {
            if mode == "decision" {
                scope.workload = "any".into();
            }
            // A coarse conclusion can veto spending, never authorise a different implementation.
            scope.implementation = "advisory".into();
            scope.hardware = "any".into();
        }
        let mut paid = 0;
        let mut evicted = false;
        let mut chosen = false;
        let mut why = "never";
        if mode != "never" {
            let mut probe = true;
            if mode != "recompute" {
                match store.retrieve(NS, &id, &scope, t) {
                    Ok(entry) => {
                        if mode == "lru" {
                            order.retain(|x| x != &id);
                            order.push_back(id.clone());
                        }
                        match &entry.record.data {
                            Experience::Decision { accept } => {
                                probe = *accept && matches!(mode, "decision" | "identity");
                                chosen = *accept;
                                why = if probe {
                                    "verify positive"
                                } else {
                                    "cached conclusion"
                                };
                            }
                            Experience::Trial {
                                baseline,
                                alternative,
                                validated,
                                ..
                            } => {
                                probe = false;
                                chosen = *validated
                                    && profitable(*baseline, *alternative, step.demand, step.setup);
                                why = "reprice evidence";
                            }
                            _ => unreachable!(),
                        }
                    }
                    Err(Status::Stale) => {
                        store.delete(NS, &id).unwrap();
                        order.retain(|x| x != &id);
                        why = "expired"
                    }
                    Err(Status::Absent) => why = "miss",
                    _ => panic!("invalid retrieval"),
                }
            } else {
                why = "recompute"
            }
            if probe {
                let (data, accept, cost) = trial(step, mode);
                chosen = accept;
                paid = cost;
                if mode != "recompute" {
                    let ttl = match mode {
                        "expiry" => 4,
                        "bounded" => 8,
                        _ => 100,
                    };
                    let previous = store.inspect(NS, &id).ok().map(|e| e.revision);
                    if previous.is_none() && order.len() == CAP {
                        store.delete(NS, &order.pop_front().unwrap()).unwrap();
                        evicted = true;
                    }
                    order.retain(|x| x != &id);
                    order.push_back(id.clone());
                    store
                        .put(NS, make(id, scope, t, ttl, data, cost), previous)
                        .unwrap();
                }
            }
        }
        peak = peak.max(store.stats()[1]);
        log.push((why, chosen && step.valid, paid, evicted, store.stats()[1]));
    }
    let elapsed = start.elapsed().as_nanos();
    json!({"actions":log,"ns":elapsed,"peak":peak,"restart_ns":restart})
}
#[path = "r1_support/synthetic.rs"]
mod synthetic;
use synthetic::synthetic;
fn scale(n: usize, loops: usize) -> Value {
    let mut s = Store::new(NS, n, 100_000_000);
    let t = Instant::now();
    let records: Vec<_> = (0..n).map(synthetic).collect();
    let build = t.elapsed().as_nanos();
    let t = Instant::now();
    for r in records {
        s.put(NS, r, None).unwrap();
    }
    let write = t.elapsed().as_nanos();
    let queries: Vec<_> = (0..1000).map(|i| synthetic(i * 7919 % n)).collect();
    let t = Instant::now();
    for i in 0..loops {
        black_box(s.inspect(NS, &queries[i % 1000].id).unwrap());
    }
    let lookup = t.elapsed().as_nanos();
    let t = Instant::now();
    for i in 0..loops {
        let q = &queries[i % 1000];
        black_box(s.retrieve(NS, &q.id, &q.scope, 1).unwrap());
    }
    let validate = t.elapsed().as_nanos();
    for mut q in queries {
        q.scope.implementation = "v2".into();
        assert!(matches!(
            s.retrieve(NS, &q.id, &q.scope, 1),
            Err(Status::Incompatible)
        ));
        assert!(matches!(s.inspect(NS, "missing"), Err(Status::Absent)));
    }
    let t = Instant::now();
    let data = s.snapshot();
    let encode = t.elapsed().as_nanos();
    let path = std::path::Path::new("target/r1-scale.bin");
    let t = Instant::now();
    s.save(path).unwrap();
    let persist = t.elapsed().as_nanos();
    let t = Instant::now();
    let mut recovered = Store::restore(NS, &std::fs::read(path).unwrap()).unwrap();
    let restore = t.elapsed().as_nanos();
    assert_eq!(data, recovered.snapshot());
    let t = Instant::now();
    recovered.delete(NS, "key-0").unwrap();
    let invalidate = t.elapsed().as_nanos();
    json!({"n":n,"bytes":data.len(),"build":build,"write":write,"lookup":lookup,
           "validate":validate,"loops":loops,"encode":encode,"persist":persist,
           "restore":restore,"invalidate":invalidate})
}
fn main() {
    assert!(!black_box(cfg!(debug_assertions)));
    for line in io::stdin().lines().map_while(io::Result::ok) {
        let (mode, data): (String, Value) = serde_json::from_str(&line).unwrap();
        let out = if mode == "scale" {
            let (n, loops) = serde_json::from_value(data).unwrap();
            scale(n, loops)
        } else {
            let steps: Vec<Step> = serde_json::from_value(data).unwrap();
            replay(&steps, &mode)
        };
        println!("{out}");
        io::stdout().flush().unwrap();
    }
}
