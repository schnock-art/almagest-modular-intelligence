use crate::net::{Example, Net, sample};
use serde_json::{Value, json};
use std::time::Instant;
struct State {
    model: Net,
    adapters: Vec<(f64, [f64; 9])>,
    work: usize,
}
impl State {
    fn new(base: &Net) -> Self {
        Self {
            model: base.clone(),
            adapters: vec![],
            work: 0,
        }
    }
    fn errors(&self, data: &[Example]) -> usize {
        data.iter()
            .filter(|e| {
                let mut z = self.model.logits(e)[0];
                if let Some((_, d)) = self.adapters.iter().find(|(key, _)| *key == e.x[3]) {
                    z += crate::net::dot(&self.model.h(e), d)
                }
                (z >= 0.) != e.y
            })
            .count()
    }
}
struct Study {
    train: Vec<Example>,
    base: Net,
    anchors: Vec<Example>,
    seed: u64,
}
impl Study {
    fn step(&self, s: &mut State, m: &str, batch: &[Example], previous: &[Example]) {
        let mut rows = batch.to_vec();
        match m {
            "joint" => {
                s.model = self.base.clone();
                rows.extend(previous)
            }
            "retrain" => {
                s.model = Net::init(self.seed);
                rows = self.train.clone();
                rows.extend(previous);
                rows.extend(batch)
            }
            "replay" => rows.extend(&self.anchors),
            "ridge" | "adapter" => {
                let mut protect = self.anchors.clone();
                protect.extend(previous);
                let mut current = s.model.clone();
                let key = batch[0].x[3];
                if m == "adapter" {
                    if !s.adapters.iter().any(|(x, _)| *x == key) {
                        s.adapters.push((key, [0.; 9]))
                    }
                    current.residual = s.adapters.iter().find(|(x, _)| *x == key).unwrap().1;
                }
                let update = current.ridge(batch, &protect);
                let weights = if m == "adapter" {
                    &mut s.adapters.iter_mut().find(|(x, _)| *x == key).unwrap().1
                } else {
                    &mut s.model.a
                };
                for (x, d) in weights.iter_mut().zip(update) {
                    *x += d
                }
                s.work += batch.len() + protect.len();
                return;
            }
            _ => (),
        }
        let epochs = if m == "retrain" { 32 } else { 16 };
        s.model.train(&rows, epochs, m == "full" || m == "retrain");
        s.work += rows.len() * epochs;
    }
}
pub fn run(seed: u64) -> Value {
    let mut rows = json!({});
    let train: Vec<_> = (0..384).map(|i| sample(seed, i, true)).collect();
    let mut base = Net::init(seed);
    base.train(&train, 32, true);
    let study = Study {
        train,
        base,
        anchors: (9000..9032).map(|i| sample(seed, i, true)).collect(),
        seed,
    };
    for env in ["separate", "overlap"] {
        let make = |j: usize, start: usize, n: usize| -> Vec<_> {
            (0..n)
                .map(|i| {
                    let mut e = sample(seed, start + j * 200 + i, false);
                    e.x[2] = if e.y { -1. } else { 1. };
                    e.x[3] = if env == "overlap" {
                        0.
                    } else {
                        [-1., -0.6, -0.2, 0.2, 0.6, 1.][j]
                    };
                    e
                })
                .collect()
        };
        let mut batches: Vec<_> = (0..6).map(|j| make(j, 1000, 16)).collect();
        batches[5] = batches[0]
            .iter()
            .map(|e| Example { y: !e.y, ..*e })
            .collect();
        let tests: Vec<_> = (0..6).map(|j| make(j, 5000, 128)).collect();
        for m in [
            "head", "full", "joint", "replay", "ridge", "adapter", "retrain",
        ] {
            let mut s = State::new(&study.base);
            let mut memory: Vec<Example> = vec![];
            let mut immediate = vec![];
            let mut transfer = 0i64;
            let mut conflicts = 0;
            let mut matrix = vec![];
            for (j, batch) in batches.iter().enumerate() {
                if batch
                    .iter()
                    .any(|e| memory.iter().any(|a| a.x == e.x && a.y != e.y))
                {
                    conflicts += 1;
                    continue;
                }
                assert!(memory.len() + batch.len() <= 80);
                transfer += study.base.errors(&tests[j]) as i64 - s.errors(&tests[j]) as i64;
                study.step(&mut s, m, batch, &memory);
                memory.extend(batch);
                immediate.push(s.errors(&tests[j]));
                matrix.push(tests[..=j].iter().map(|a| s.errors(a)).collect::<Vec<_>>());
            }
            let now = Instant::now();
            let final_errors: Vec<_> = tests[..5].iter().map(|a| s.errors(a)).collect();
            let inference = now.elapsed().as_nanos() as u64;
            let backward: i64 = (0..4)
                .map(|j| final_errors[j] as i64 - immediate[j] as i64)
                .sum();
            let mut restored = State::new(&study.base);
            memory.clear();
            for j in [0, 2, 3, 4] {
                study.step(&mut restored, m, &batches[j], &memory);
                memory.extend(&batches[j]);
            }
            let after: Vec<_> = tests[..5].iter().map(|a| restored.errors(a)).collect();
            rows[env][m] = json!({"matrix":matrix,"immediate":immediate,"final":final_errors,"loss":backward,"forward":transfer,
 "conflicts":conflicts,"anchors":s.errors(&study.anchors)as i64-study.base.errors(&study.anchors)as i64,"inference_ns":inference,
 "over_budget":s.work>32*(384+memory.len()+16),"work":s.work,"rollback_work":restored.work,
 "rollback":after,"retired":1,"adapters":s.adapters.len(),"change":s.model.change(&study.base)});
        }
    }
    rows
}
