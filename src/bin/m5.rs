//! Opt-in M5 worker. Input generation and independent evaluation are outside lifetimes.
use nalgebra::{DMatrix, DVector, Dyn, linalg::Cholesky};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{
    hint::black_box,
    io::{self, Write},
    time::Instant,
};

#[derive(Clone, Copy, PartialEq, Debug, Serialize)]
struct Dependency {
    key: usize,
    revision: usize,
    n: usize,
    frame: u16,
    units: u16,
    observation: usize,
    implementation: u16,
    spd: bool,
    tolerance_ppb: u32,
}
impl Dependency {
    fn new(key: usize, revision: usize, n: usize) -> Self {
        assert!(key < 64 && (1..=96).contains(&n) && revision < 256);
        Self {
            key,
            revision,
            n,
            frame: 1,
            units: 1,
            observation: revision,
            implementation: 1,
            spd: true,
            tolerance_ppb: 1,
        }
    }
}
struct Job {
    dep: Dependency,
    a: DMatrix<f64>,
    b: DVector<f64>,
}
impl Job {
    fn new([key, v, n, q]: [usize; 4]) -> Self {
        let dep = Dependency::new(key, v, n);
        // Strictly diagonally dominant and symmetric. Scope fixes the complete generator.
        let a = DMatrix::from_fn(n, n, |i, j| {
            if i == j {
                n as f64 + 2. + v as f64
            } else {
                ((i + j + key * 3 + i * j + v) % 17) as f64 / 20.
            }
        });
        let b = DVector::from_fn(n, |i, _| ((i * 7 + q * 13) % 37) as f64 - 18.);
        Self { dep, a, b }
    }
    fn check(&self, x: &DVector<f64>) -> bool {
        x.len() == self.dep.n
            && x.iter().all(|v| v.is_finite())
            && (&self.a * x - &self.b).iter().all(|v| v.abs() <= 1e-9)
    }
}
enum State {
    Scalar(f64),
    Factor(Cholesky<f64, Dyn>),
}
impl State {
    fn build(j: &Job) -> Self {
        if j.dep.n == 1 {
            Self::Scalar(j.a[(0, 0)])
        } else {
            Self::Factor(j.a.clone().cholesky().expect("SPD"))
        }
    }
    fn solve(&self, j: &Job) -> DVector<f64> {
        match self {
            Self::Scalar(x) => DVector::from_element(1, j.b[0] / x),
            Self::Factor(c) => c.solve(&j.b),
        }
    }
}
struct Entry {
    dep: Dependency,
    state: State,
    born: usize,
    last: usize,
    hits: usize,
}
impl Entry {
    fn bytes(&self) -> usize {
        if self.dep.n == 1 {
            0
        } else {
            8 * self.dep.n.pow(2)
        }
    }
    fn transfer(&self, j: &Job) -> Option<DVector<f64>> {
        if self.dep != j.dep {
            return None;
        }
        let x = self.state.solve(j);
        j.check(&x).then_some(x)
    }
}
#[derive(Deserialize, Debug, PartialEq, Clone, Copy)]
#[serde(rename_all = "snake_case")]
enum Policy {
    Never,
    Lru,
    Fifo,
    Lfu,
    Random,
    Expiry,
    Frequency,
    Cost,
    Density,
    Adaptive,
    Threshold,
    History,
    Copy,
}
#[derive(Default, Serialize)]
struct Stats {
    hits: usize,
    bypass: usize,
    invalid: usize,
    evict: usize,
    admit: usize,
    reacquire: usize,
    peak: usize,
    records: usize,
}
#[derive(Default, Clone, Copy)]
struct History {
    last: usize,
    count: usize,
    admitted: bool,
}
fn score(p: Policy, e: &Entry, t: usize) -> usize {
    let n = e.dep.n;
    match p {
        Policy::Fifo => e.born,
        Policy::Lfu => e.hits,
        Policy::Cost => n.pow(3),
        Policy::Density => n * (1 + e.hits),
        Policy::Adaptive => n * (1 + e.hits.min(8)) * 128 / (1 + t - e.last),
        _ => e.last,
    }
}
#[derive(Deserialize)]
struct Request {
    jobs: Vec<[usize; 4]>,
    policy: Policy,
    cap: usize,
    bytes: usize,
    loops: usize,
    trace: bool,
    seed: u64,
}
fn lifetime(r: &Request, jobs: &[Job], log: &mut Vec<Value>) -> (Stats, f64) {
    let p = r.policy;
    if p == Policy::Never && !r.trace {
        let mut sum = 0.;
        for j in jobs {
            let x = State::build(j).solve(j);
            assert!(j.check(&x));
            sum += black_box(x[0]);
        }
        return (
            Stats {
                bypass: jobs.len(),
                ..Stats::default()
            },
            sum,
        );
    }
    let mut store: Vec<Entry> = Vec::with_capacity(if p == Policy::Never { 0 } else { r.cap });
    let mut history = [History::default(); 64];
    let mut bytes = 0;
    let mut s = Stats::default();
    let mut rng = r.seed;
    let mut sum = 0.;
    for (t, j) in jobs.iter().enumerate() {
        let start = r.trace.then(Instant::now);
        let d = j.dep;
        let h = &mut history[d.key];
        let prior = h.count;
        let recent = prior > 0 && t - h.last <= 32;
        h.count += 1;
        h.last = t;
        let consult = match p {
            Policy::Never => false,
            Policy::Threshold | Policy::Cost | Policy::Density => d.n >= 8,
            Policy::Adaptive => d.n >= 8 && (recent || d.n >= 40 || t % 16 == 0),
            Policy::History => recent,
            _ => true,
        };
        let lookup = r.trace.then(Instant::now);
        let pos = if consult {
            store.iter().position(|e| e.dep.key == d.key)
        } else {
            s.bypass += 1;
            None
        };
        let validation = r.trace.then(Instant::now);
        let mut result = None;
        let mut event = if consult { "miss" } else { "bypass" };
        if let Some(i) = pos {
            let e = &mut store[i];
            result = if p == Policy::Expiry && t - e.born >= 24 {
                None
            } else if p == Policy::Copy {
                let copy = Entry {
                    dep: e.dep,
                    state: match &e.state {
                        State::Scalar(x) => State::Scalar(*x),
                        State::Factor(x) => State::Factor(x.clone()),
                    },
                    born: e.born,
                    last: e.last,
                    hits: e.hits,
                };
                copy.transfer(j)
            } else {
                e.transfer(j)
            };
            if result.is_some() {
                e.last = t;
                e.hits += 1;
                s.hits += 1;
                event = "hit";
            } else {
                result = None;
                bytes -= store.swap_remove(i).bytes();
                s.invalid += 1;
                event = "invalidate";
            }
        }
        let build = r.trace.then(Instant::now);
        let mut victims = vec![];
        let mut admitted = false;
        let mut phases = [0u128; 3];
        let x = if let Some(x) = result {
            x
        } else {
            let state = State::build(j);
            let execute = r.trace.then(Instant::now);
            let x = state.solve(j);
            assert!(j.check(&x));
            let maintain = r.trace.then(Instant::now);
            let e = Entry {
                dep: d,
                state,
                born: t,
                last: t,
                hits: 0,
            };
            let size = e.bytes();
            rng = rng.wrapping_mul(6364136223846793005).wrapping_add(1);
            let accept = match p {
                Policy::Random => rng >> 63 == 1,
                Policy::Frequency => prior >= 1,
                _ => true,
            };
            let ranked = matches!(p, Policy::Adaptive | Policy::Density | Policy::Cost);
            let can_fit = || {
                let mut available = r.bytes - bytes;
                let mut slots = r.cap - store.len();
                for old in &store {
                    if score(p, old, t) <= score(p, &e, t) {
                        available += old.bytes();
                        slots += 1;
                    }
                }
                available >= size && slots > 0
            };
            if consult
                && accept
                && size <= r.bytes
                && (!ranked || (store.len() < r.cap && bytes + size <= r.bytes) || can_fit())
            {
                while store.len() >= r.cap || bytes + size > r.bytes {
                    let i = if p == Policy::Random {
                        (rng >> 32) as usize % store.len()
                    } else {
                        (0..store.len())
                            .min_by_key(|i| score(p, &store[*i], t))
                            .unwrap()
                    };
                    if matches!(p, Policy::Adaptive | Policy::Density | Policy::Cost)
                        && score(p, &store[i], t) > score(p, &e, t)
                    {
                        break;
                    }
                    if r.trace {
                        victims.push(store[i].dep.key)
                    }
                    bytes -= store.swap_remove(i).bytes();
                    s.evict += 1;
                }
                if store.len() < r.cap && bytes + size <= r.bytes {
                    s.reacquire += usize::from(h.admitted);
                    h.admitted = true;
                    bytes += size;
                    store.push(e);
                    s.admit += 1;
                    admitted = true;
                    s.peak = s.peak.max(bytes);
                    s.records = s.records.max(store.len());
                }
            }
            if let (Some(b), Some(a), Some(m)) = (build, execute, maintain) {
                phases = [
                    (a - b).as_nanos(),
                    (m - a).as_nanos(),
                    m.elapsed().as_nanos(),
                ]
            }
            x
        };
        sum += black_box(x[0]);
        if let (Some(a), Some(b), Some(c), Some(f)) = (start, lookup, validation, build) {
            log.push(json!({"dependency":d,"event":event,"recent":recent,"prior":prior,"consult":consult,"admitted":admitted,"evicted":victims,"resident_bytes":bytes,"result":x.as_slice(),"ns":[(b-a).as_nanos(),(c-b).as_nanos(),(f-c).as_nanos(),phases[0],phases[1],phases[2]]}));
        }
    }
    (s, sum)
}

// A directed edge insertion affects every predecessor of its tail.
fn insert(rows: &mut [u128], [u, v]: [usize; 2]) {
    let next = rows[v];
    for r in rows {
        if *r & (1 << u) != 0 {
            *r |= next
        }
    }
}
fn graph(data: Value) -> Value {
    let (n, edges, loops): (usize, Vec<[usize; 2]>, usize) = serde_json::from_value(data).unwrap();
    assert!(n <= 120);
    let mut out = vec![];
    for mode in 0..3 {
        let start = Instant::now();
        let mut answers = vec![];
        for _ in 0..loops {
            let initial = || (0..n).map(|i| 1u128 << i).collect::<Vec<_>>();
            let mut rows = initial();
            answers.clear();
            for (i, &edge) in edges.iter().enumerate() {
                let root = i % n;
                let mask = match mode {
                    0 => {
                        rows[edge[0]] |= 1 << edge[1];
                        let mut todo = 1u128 << root;
                        let mut done = 0;
                        while todo != 0 {
                            let k = todo.trailing_zeros();
                            done |= 1 << k;
                            todo = (todo | rows[k as usize]) & !done
                        }
                        done
                    }
                    1 => {
                        rows = initial();
                        for e in &edges[..=i] {
                            insert(&mut rows, *e)
                        }
                        rows[root]
                    }
                    _ => {
                        insert(&mut rows, edge);
                        rows[root]
                    }
                };
                answers.push(black_box([mask as u64, (mask >> 64) as u64]));
            }
        }
        out.push(json!([start.elapsed().as_nanos(), answers]));
    }
    json!(out)
}
fn latent(data: Value) -> Value {
    use ami::m31_model::Artifact;
    let (model, input, loops): (Artifact, [f64; 4], usize) = serde_json::from_value(data).unwrap();
    let bound = model.bind().unwrap();
    assert_eq!(model.layers.len(), 3);
    let layer = |i: usize, a: &[f64]| {
        let l = &model.layers[i];
        let mut b = [0.; 64];
        for (j, r) in b.iter_mut().enumerate().take(l.output) {
            *r = l.bias[j];
            for (k, v) in a.iter().enumerate().take(l.input) {
                *r += v * l.weights[k * l.output + j]
            }
            if i < 2 {
                *r = r.max(0.)
            }
        }
        b
    };
    let start = Instant::now();
    let hidden = layer(1, &layer(0, &input));
    let build = start.elapsed().as_nanos();
    let truth = bound.infer(input).unwrap();
    let mut out = vec![];
    for m in 0..3 {
        let start = Instant::now();
        let mut answer = [0.; 4];
        for _ in 0..loops {
            answer = match m {
                0 => bound.infer(black_box(input)).unwrap(),
                1 => layer(2, black_box(&hidden))[..4].try_into().unwrap(),
                _ => {
                    let bytes = black_box(hidden.map(f64::to_le_bytes));
                    layer(2, &bytes.map(f64::from_le_bytes))[..4]
                        .try_into()
                        .unwrap()
                }
            };
            assert_eq!(black_box(answer), truth);
        }
        out.push(json!([start.elapsed().as_nanos(), answer]));
    }
    json!([build, out])
}
fn main() {
    assert!(!black_box(cfg!(debug_assertions)));
    for line in io::stdin().lines().map_while(Result::ok) {
        let (cmd, data): (String, Value) = serde_json::from_str(&line).unwrap();
        let reply = match cmd.as_str() {
            "graph" => graph(data),
            "latent" => latent(data),
            "run" => {
                let r: Request = serde_json::from_value(data).unwrap();
                assert!(r.cap > 0 && r.cap <= 64 && r.loops > 0);
                let jobs: Vec<_> = r.jobs.iter().copied().map(Job::new).collect();
                let mut log = vec![];
                let mut last = None;
                let start = Instant::now();
                for _ in 0..r.loops {
                    last = Some(black_box(lifetime(&r, &jobs, &mut log)))
                }
                let ns = start.elapsed().as_nanos();
                let (stats, sum) = last.unwrap();
                json!({"ns":ns,"stats":stats,"sum":sum,"trace":log,"slot":size_of::<Entry>(),"history":size_of::<[History;64]>()})
            }
            _ => panic!("invalid operation"),
        };
        println!("{reply}");
        io::stdout().flush().unwrap();
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn fail_closed() {
        let mut j = Job::new([1, 0, 8, 9]);
        let mut e = Entry {
            dep: j.dep,
            state: State::build(&j),
            born: 0,
            last: 0,
            hits: 0,
        };
        assert!(e.transfer(&j).is_some());
        let d = j.dep;
        for bad in [
            Dependency { n: 9, ..d },
            Dependency { units: 0, ..d },
            Dependency { frame: 2, ..d },
            Dependency {
                implementation: 2,
                ..d
            },
            Dependency { spd: false, ..d },
            Dependency {
                observation: 1,
                ..d
            },
            Dependency { revision: 1, ..d },
            Dependency { key: 2, ..d },
            Dependency {
                tolerance_ppb: 0,
                ..d
            },
        ] {
            j.dep = bad;
            assert!(e.transfer(&j).is_none());
        }
        j.dep = d;
        e.state = State::build(&Job::new([1, 2, 8, 9]));
        assert!(e.transfer(&j).is_none());
    }
    #[test]
    fn transitive() {
        let mut v = [1, 2, 4, 8];
        for e in [[0, 1], [2, 3], [1, 2]] {
            insert(&mut v, e)
        }
        assert_eq!(v, [15, 14, 12, 8]);
    }

    #[test]
    fn damaged_diagonal_requires_reconstruction() {
        let job = Job::new([2, 0, 24, 17]);
        let State::Factor(factor) = State::build(&job) else {
            panic!()
        };
        let mut damaged = factor.unpack();
        damaged[(0, 0)] *= 1.01;
        let e = Entry {
            dep: job.dep,
            state: State::Factor(Cholesky::pack_dirty(damaged)),
            born: 0,
            last: 0,
            hits: 0,
        };
        assert!(e.transfer(&job).is_none());
        assert!(job.check(&State::build(&job).solve(&job)));
    }

    #[test]
    fn changed_topology_requires_rebuilding_closure() {
        let mut current = [1, 2, 4, 8];
        for e in [[0, 1], [1, 2], [2, 3]] {
            insert(&mut current, e)
        }
        let mut rebuilt = [1, 2, 4, 8];
        for e in [[0, 1], [2, 3]] {
            insert(&mut rebuilt, e)
        }
        assert_eq!(current[0], 15);
        assert_eq!(rebuilt[0], 3);
        assert_eq!(rebuilt[1], 2);
    }
}
