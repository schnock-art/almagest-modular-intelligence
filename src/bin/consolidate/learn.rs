use crate::net::{self, Example, Net, sigmoid};
use serde::Serialize;
use serde_json::{Value, json};
use std::{hint::black_box, time::Instant};
fn point(seed: u64, i: usize, shift: bool) -> Example {
    let mut e = net::sample(seed, i, false);
    if shift {
        e.x[3] = 0.9
    }
    e.y ^= e.x[3] > 0.8;
    e
}
fn teacher(seed: u64) -> Net {
    let mut n = Net::init(seed);
    n.train(
        &(0..512).map(|i| point(seed, i, false)).collect::<Vec<_>>(),
        32,
        true,
    );
    n
}
fn logits(n: &Net, e: &Example) -> [f64; 2] {
    let mut z = n.logits(e);
    if e.x[3] > 0.8 {
        z[0] += if e.x[0] >= 0. { -6. } else { 6. }
    }
    z
}
#[derive(Serialize)]
struct Small {
    w: Vec<[f64; 5]>,
    a: Vec<[f64; 2]>,
    bias: [f64; 2],
}
impl Small {
    fn fit(seed: u64, width: usize, soft: bool, n: &Net) -> Self {
        let first = if width > 2 { 32 } else { 20 };
        let mut s = Self {
            w: (0..width)
                .map(|i| std::array::from_fn(|j| net::val(seed, 920, i * 5 + j) * 0.4))
                .collect(),
            a: (0..if width == 0 { 4 } else { width })
                .map(|i| {
                    [
                        net::val(seed, 920, first + 2 * i) * 0.4,
                        net::val(seed, 920, first + 1 + 2 * i) * 0.4,
                    ]
                })
                .collect(),
            bias: [0.; 2],
        };
        let data: Vec<_> = (1000..1512)
            .map(|i| {
                let e = point(seed, i, false);
                let y = if soft {
                    logits(n, &e).map(sigmoid)
                } else {
                    [f64::from(e.y), f64::from(e.aux)]
                };
                (e, y)
            })
            .collect();
        for _ in 0..32 {
            for (e, y) in &data {
                let (h, z) = s.forward(e);
                let delta = [
                    0.035 * (y[0] - sigmoid(z[0])),
                    0.035 * (y[1] - sigmoid(z[1])),
                ];
                for (v, d) in s.bias.iter_mut().zip(delta) {
                    *v += d
                }
                for (j, head) in s.a.iter_mut().enumerate() {
                    if width > 0 {
                        let dz =
                            net::dot(head, &delta) * if width == 1 { 1. } else { 1. - h[j] * h[j] };
                        for (w, x) in s.w[j].iter_mut().zip(e.x.into_iter().chain([1.])) {
                            *w += dz * x
                        }
                    }
                    for (v, d) in head.iter_mut().zip(delta) {
                        *v += d * h[j]
                    }
                }
            }
        }
        s
    }
    fn forward(&self, e: &Example) -> ([f64; 5], [f64; 2]) {
        let mut h = [0.; 5];
        h[..4].copy_from_slice(&e.x);
        for (i, w) in self.w.iter().enumerate() {
            let v = w[4] + (0..4).map(|j| w[j] * e.x[j]).sum::<f64>();
            h[i] = if self.w.len() == 1 { v } else { v.tanh() }
        }
        let mut out = self.bias;
        for (a, x) in self.a.iter().zip(h) {
            out[0] += x * a[0];
            out[1] += x * a[1]
        }
        (h, out)
    }
    fn params(&self) -> usize {
        self.w.len() * 5 + self.a.len() * 2 + 2
    }
}
fn elapsed(t: Instant) -> u64 {
    t.elapsed().as_nanos() as u64
}
fn bench(f: &impl Fn(&Example) -> [f64; 2], data: &[Example]) -> [u64; 3] {
    [(); 3].map(|_| {
        let now = Instant::now();
        for e in data {
            black_box(f(black_box(e)));
        }
        elapsed(now)
    })
}
fn evaluate(n: &Net, f: &impl Fn(&Example) -> [f64; 2], data: &[Example]) -> Value {
    let mut errors = [0; 2];
    let mut disagree = [0; 2];
    let mut abstain = 0;
    let mut brier = 0.;
    let mut rare = 0;
    let mut rare_errors = 0;
    let mut reach = [0; 2];
    let mut sensitive = 0;
    for e in data {
        let z = f(e);
        let target = logits(n, e);
        for (i, label) in [e.y, e.aux].into_iter().enumerate() {
            errors[i] += usize::from((z[i] >= 0.) != label);
            disagree[i] += usize::from((z[i] >= 0.) != (target[i] >= 0.));
        }
        if e.x[3] > 0.8 {
            rare += 1;
            rare_errors += usize::from((z[0] >= 0.) != e.y)
        }
        brier += (sigmoid(z[0]) - f64::from(e.y)).powi(2);
        sensitive += usize::from(z[0] < 0. && z[0] >= -1.);
        if z[0].abs() < 0.5 {
            abstain += 1
        } else {
            reach[usize::from(z[0] >= 0.)] += 1
        }
    }
    json!({"errors":errors,"disagree":disagree,"abstain":abstain,"reach":reach,"brier":brier/data.len()as f64,
 "rare":rare,"rare_errors":rare_errors,"sensitive":sensitive,"ns":bench(f,data)})
}
pub fn run(seed: u64) -> Value {
    let now = Instant::now();
    let n = teacher(seed);
    let base = elapsed(now);
    let batch = |start, len, shift| {
        (start..start + len)
            .map(|i| point(seed, i, shift))
            .collect::<Vec<_>>()
    };
    let cal = batch(2000, 128, false);
    let eval = batch(3000, 512, false);
    let shift = batch(4000, 512, true);
    let mut rows = json!({"source":n});
    for (name, width, soft) in [
        ("teacher", 0, false),
        ("wrapper", 0, false),
        ("manual", 0, false),
        ("linear", 0, true),
        ("rank1", 1, true),
        ("independent", 2, false),
        ("distilled", 2, true),
        ("hybrid", 2, true),
    ] {
        let now = Instant::now();
        let small = (!matches!(name, "teacher" | "wrapper" | "manual"))
            .then(|| Small::fit(seed, width, soft, &n));
        let train = if name == "teacher" {
            base
        } else if small.is_some() {
            elapsed(now)
        } else {
            0
        };
        let f = |e: &Example| match name {
            "manual" => [4. * e.x[0], 4. * e.x[1]],
            "wrapper" => black_box(logits as fn(&Net, &Example) -> [f64; 2])(&n, e),
            "teacher" => logits(&n, e),
            "hybrid" if e.x[3] > 0.8 => logits(&n, e),
            _ => small.as_ref().unwrap().forward(e).1,
        };
        let now = Instant::now();
        for e in &cal {
            black_box((logits(&n, e), f(e)));
        }
        let validation = elapsed(now);
        let params = small
            .as_ref()
            .map_or(if name == "manual" { 0 } else { 58 }, Small::params)
            + if name == "hybrid" { 58 } else { 0 };
        rows[name] = json!({"normal":evaluate(&n,&f,&eval),"shift":evaluate(&n,&f,&shift),"params":params,"training_ns":train,"validation_ns":validation,"student":small});
    }
    rows
}

pub fn repairs(seed: u64) -> Value {
    let n = teacher(seed);
    let student = Small::fit(seed, 2, true, &n);
    let linear = Small::fit(seed, 0, true, &n);
    let mut out = json!({});
    for (name, taps) in [
        ("modular", &[1, 2, 3][..]),
        ("wrapper", &[1, 2, 3]),
        ("simplified", &[2, 3]),
        ("partial", &[1, 3]),
        ("student", &[3]),
        ("hybrid", &[2, 3]),
    ] {
        // The projection is the non-bias head contribution. Keep distinct
        // early, biased and post-adjustment readouts in the audit harness.
        let scores = |e: &Example| {
            let (projection, bias, final_z, aux) = match name {
                "student" | "hybrid" if name == "student" || e.x[3] <= 0.8 => {
                    let z = student.forward(e).1;
                    (z[0] - student.bias[0], student.bias[0], z[0], z[1])
                }
                "partial" => {
                    let z = linear.forward(e).1;
                    (z[0] - linear.bias[0], linear.bias[0], z[0], n.logits(e)[1])
                }
                _ => {
                    let z = logits(&n, e);
                    (
                        z[0] - n.a[8]
                            - if e.x[3] > 0.8 {
                                if e.x[0] >= 0. { -6. } else { 6. }
                            } else {
                                0.
                            },
                        n.a[8],
                        z[0],
                        z[1],
                    )
                }
            };
            [aux, projection, projection + bias, final_z]
        };
        let prior_tap = taps[0];
        for fault in 1..=3 {
            let now = Instant::now();
            let mut probes = 0;
            let mut selected = None;
            let mut lo = 1;
            for &tap in taps {
                let drift = (5000..5032)
                    .map(|i| {
                        let clean = scores(&point(seed, i, false))[tap];
                        let actual = black_box(clean + if tap >= fault { 2. } else { 0. });
                        probes += 1;
                        actual - clean
                    })
                    .sum::<f64>()
                    / 32.;
                if drift.abs() > 0.1 {
                    selected = Some(tap);
                    break;
                }
                lo = tap + 1;
            }
            let tap = selected.unwrap();
            let conflict = (5000..5032).any(|i| {
                let z = scores(&point(seed, i, false))[3];
                (z + 2. >= 0.) != (z >= 0.)
            });
            // The conflicting task requires the shifted score itself as well
            // as its sign. Do not change a shared output under incompatible targets.
            let targets = (5000..5032).map(|i| scores(&point(seed, i, false))[3]);
            let incompatible = targets.into_iter().any(|z| (z + 2. - z).abs() > 1e-8);
            let diagnose_ns = elapsed(now);
            for (mode, correction) in [("local", tap), ("output", 3), ("rollback", fault)] {
                let now = Instant::now();
                let mut changes = [0; 4];
                let mut prior = 0;
                let mut regression = 0;
                for i in 6000..6256 {
                    let e = point(seed, i, false);
                    let good = scores(&e);
                    for j in 0..=3 {
                        let offset = 2. * (f64::from(j >= fault) - f64::from(j >= correction));
                        let changed = (good[j] + offset >= 0.) != (good[j] >= 0.);
                        changes[j] += usize::from(changed);
                        let previous =
                            good[j] + 2. * (f64::from(j > 0) - f64::from(j >= prior_tap));
                        let sequential = if mode == "rollback" {
                            good[j]
                        } else {
                            previous + offset
                        };
                        regression += usize::from(
                            (previous >= 0.) == (good[j] >= 0.)
                                && (sequential >= 0.) != (good[j] >= 0.),
                        );
                        prior += usize::from((sequential >= 0.) != (good[j] >= 0.));
                    }
                }
                out[name][fault.to_string()][mode] = json!({"changes":changes,"prediction":[false,fault<=1&&1<correction,fault<=2&&2<correction,false],
 "ambiguity":tap-lo+1,"probes":probes,"conflict_refused":incompatible,"sign_conflict":conflict,"changes_after_prior":prior,"regression":regression,
 "bytes":if mode=="rollback"{match name{"student"=>128,"partial"=>544,"hybrid"=>592,_=>464}}else{8},"diagnose_ns":diagnose_ns,"audit_ns":elapsed(now)});
            }
        }
    }
    out
}
fn forecast(taps: &[usize]) -> f64 {
    (1..=3).filter(|site| !taps.contains(site)).count() as f64 / 3.
}
impl Small {
    fn exposed(&self, e: &Example, edits: [f64; 3]) -> [f64; 4] {
        let (mut h, _) = self.forward(e);
        h[0] += edits[0];
        let mut z = self.bias;
        for (w, v) in self.a.iter().zip(h) {
            z[0] += w[0] * v;
            z[1] += w[1] * v
        }
        z[0] += edits[1];
        [z[0] + edits[2], z[1], h[0], z[0] - 1.]
    }
}
fn localize(taps: &[usize], probe: impl Fn(usize, usize) -> f64) -> [f64; 3] {
    let mut fix = [0.; 3];
    for &tap in taps {
        let mean = (5000..5016).map(|i| probe(tap, i)).sum::<f64>() / 16.;
        if mean.abs() > 1e-10 {
            fix[tap - 1] = -mean;
            break;
        }
    }
    fix
}
pub fn transfer(seed: u64) -> Value {
    let n = teacher(seed);
    let mut data = json!({});
    for width in 3..=5 {
        let student = Small::fit(seed, width, width != 5, &n);
        let mut rows = vec![];
        for taps in [&[1, 2, 3][..], &[1, 3], &[3]] {
            let prediction = forecast(taps);
            let mut changes = [0; 4];
            let mut loss = 0.;
            let mut failures = 0;
            let mut rollback = 0;
            for trial in 0..30 {
                let mut injection = [0.; 3];
                injection[crate::world::draw(seed, trial, 19) % 3] = 0.75;
                let fix = localize(taps, |tap, i| {
                    let e = point(seed, i, false);
                    let readout = [2, 3, 0][tap - 1];
                    student.exposed(&e, injection)[readout] - student.exposed(&e, [0.; 3])[readout]
                });
                let mut bad = false;
                for i in 6000..6128 {
                    let e = point(seed, i, false);
                    let good = student.exposed(&e, [0.; 3]);
                    let restored = student.forward(&e).1;
                    rollback += usize::from(good[..2] != restored);
                    let repaired =
                        student.exposed(&e, std::array::from_fn(|k| injection[k] + fix[k]));
                    for j in 0..4 {
                        if (good[j] >= 0.) != (repaired[j] >= 0.) {
                            changes[j] += 1;
                            bad = true
                        }
                    }
                }
                failures += usize::from(bad);
                loss += (prediction - f64::from(bad)).abs();
            }
            rows.push(json!({"taps":taps,"risk":prediction,"changes":changes,"mae":loss/30.,"failures":failures,"rollback":rollback}));
        }
        data[width.to_string()] = json!(rows);
    }
    data
}
