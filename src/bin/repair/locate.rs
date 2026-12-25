use crate::world::draw;
use serde_json::{Value, json};

pub struct Probe<'a> {
    pub steps: &'a [i32],
    pub observed: &'a [Option<i32>],
}
impl Probe<'_> {
    pub fn residual(&self, index: usize) -> Option<i32> {
        self.observed[index].map(|y| y - self.steps[..=index].iter().sum::<i32>())
    }
    fn local(&self, i: usize) -> Option<i32> {
        let l = if i == 0 { 0 } else { self.residual(i - 1)? };
        Some(self.residual(i)? - l)
    }
}
fn diagnose(probe: &Probe, mode: &str, order: &[usize]) -> (Vec<usize>, usize) {
    let mut hits = vec![];
    let mut cost = 0;
    match mode {
        "endpoint" => {
            cost = 1;
            if probe.residual(3) != Some(0) {
                hits.extend(0..4)
            }
        }
        "selective" => {
            let mid = probe.residual(1).unwrap();
            let end = probe.residual(3).unwrap();
            cost = 2;
            for (i, left, right) in [(0, 0, mid), (2, mid, end)] {
                if left == right {
                    continue;
                }
                if let Some(inner) = probe.residual(i) {
                    cost += 1;
                    if inner != left {
                        hits.push(i)
                    }
                    if inner != right {
                        hits.push(i + 1)
                    }
                } else {
                    hits.extend([i, i + 1])
                }
            }
        }
        _ => {
            for &i in order {
                if i == 1 && probe.observed[0].is_none() {
                    continue;
                }
                cost += 1;
                if let Some(delta) = probe.local(i) {
                    if delta != 0 {
                        hits.push(i)
                    }
                } else if probe.residual(1) != Some(0) {
                    hits.extend([0, 1])
                }
                if mode != "exhaustive" && !hits.is_empty() {
                    break;
                }
            }
        }
    }
    (hits, cost)
}
pub fn run(seed: u64) -> Value {
    let mut rows = json!({});
    for env in [
        "single",
        "shared",
        "double",
        "compensate",
        "regional",
        "learned",
        "hidden",
    ] {
        for mode in ["selective", "exhaustive", "fixed", "random", "endpoint"] {
            let (
                mut exact,
                mut top,
                mut two,
                mut probes,
                mut size,
                mut uncertain,
                mut guesses,
                mut time,
            ) = (0, 0, 0, 0, 0, 0, 0, 0u64);
            for g in 0..32 {
                let mut steps = [0; 4];
                for (j, v) in steps.iter_mut().enumerate() {
                    *v = 1 + (draw(seed, g, j) % 5) as i32
                }
                let first = match env {
                    "shared" | "learned" => 0,
                    "hidden" => draw(seed, g, 8) % 2,
                    _ => draw(seed, g, 8) % 4,
                };
                let mut truth = vec![first];
                if matches!(env, "double" | "compensate") {
                    truth.push((first + 1) % 4)
                }
                let mut order = [0, 1, 2, 3];
                if mode == "random" {
                    order.sort_by_key(|i| draw(seed, g, 10 + *i));
                }
                let mut found = vec![];
                for x in [-4, 4] {
                    let samples = [-1, 1];
                    let slope = samples.iter().map(|v| v * v).sum::<i32>() / 2;
                    let mut y = x;
                    let mut obs = [None; 4];
                    for j in 0..4 {
                        y += steps[j];
                        if first == j {
                            y += match env {
                                "regional" if x < 0 => 0,
                                "learned" => (slope + 1) * x - x,
                                _ => 3,
                            }
                        }
                        if truth.get(1) == Some(&j) {
                            y += if env == "compensate" { -3 } else { 3 }
                        }
                        if !(env == "hidden" && j == 0) {
                            obs[j] = Some(y - x);
                        }
                    }
                    let start = std::time::Instant::now();
                    let (v, n) = diagnose(
                        &Probe {
                            steps: &steps,
                            observed: &obs,
                        },
                        mode,
                        &order,
                    );
                    time += start.elapsed().as_nanos() as u64;
                    probes += n;
                    for j in v {
                        if !found.contains(&j) {
                            found.push(j)
                        }
                    }
                }
                size += found.len();
                guesses += usize::from(found.len() == 1);
                uncertain += usize::from(found.is_empty() || found.len() > 1 && env == "hidden");
                top += usize::from(found.first().is_some_and(|i| truth.contains(i)));
                two += usize::from(found.iter().take(2).any(|i| truth.contains(i)));
                exact += usize::from(
                    found.len() == truth.len() && found.iter().all(|i| truth.contains(i)),
                );
            }
            rows[env][mode] = json!({"exact":exact,"top":top,"two":two,"probes":probes,"size":size,"uncertain":uncertain,"singleton":guesses,"ns":time});
        }
    }
    rows
}
