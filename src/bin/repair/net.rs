use crate::world::draw;
use serde::Serialize;
use serde_json::{Value, json};
use std::time::Instant;

#[derive(Clone, Copy, Debug)]
pub struct Example {
    pub x: [f64; 4],
    pub y: bool,
    pub aux: bool,
    pub offset: f64,
}
pub fn val(seed: u64, i: usize, k: usize) -> f64 {
    (draw(seed, i, k) % 2000) as f64 / 1000. - 1.
}
pub fn sample(seed: u64, i: usize, train: bool) -> Example {
    let mut x = std::array::from_fn(|k| val(seed, i, k));
    let y = x[0] >= 0.;
    if train && draw(seed, i, 4) % 10 < 8 {
        x[2] = sign(y)
    }
    Example {
        x,
        y,
        aux: x[1] >= 0.,
        offset: 0.,
    }
}
fn sign(b: bool) -> f64 {
    if b { 1. } else { -1. }
}
#[derive(Clone, Debug, Serialize)]
pub struct Net {
    pub w: [[f64; 5]; 8],
    pub a: [f64; 9],
    pub b: [f64; 9],
    pub residual: [f64; 9],
}
pub fn dot<const N: usize>(a: &[f64; N], b: &[f64; N]) -> f64 {
    a.iter().zip(b).map(|(a, b)| a * b).sum()
}
pub fn sigmoid(x: f64) -> f64 {
    1. / (1. + (-x).exp())
}
impl Net {
    pub fn init(seed: u64) -> Self {
        let w = std::array::from_fn(|j| {
            std::array::from_fn(|k| {
                if k == 4 {
                    0.
                } else {
                    0.4 * val(seed, 900, j * 5 + k)
                }
            })
        });
        let head = |j: usize| {
            std::array::from_fn(|k| {
                if k == 8 {
                    0.
                } else {
                    0.4 * val(seed, 901 + j, k)
                }
            })
        };
        Self {
            w,
            a: head(0),
            b: head(1),
            residual: [0.; 9],
        }
    }
    pub fn h(&self, e: &Example) -> [f64; 9] {
        let [a, b, c, d] = e.x;
        std::array::from_fn(|i| {
            if i == 8 {
                1.
            } else {
                dot(&self.w[i], &[a, b, c, d, 1.]).tanh()
            }
        })
    }
    pub fn logits(&self, e: &Example) -> [f64; 2] {
        let h = self.h(e);
        let mut z = dot(&h, &self.a) + e.offset;
        if self.residual != [0.; 9] {
            z += dot(&h, &self.residual)
        }
        [z, dot(&h, &self.b)]
    }
    pub fn train(&mut self, data: &[Example], epochs: usize, full: bool) {
        for _ in 0..epochs {
            for e in data {
                let h = self.h(e);
                let da = 0.035
                    * (f64::from(e.y)
                        - sigmoid(dot(&self.a, &h) + e.offset + dot(&self.residual, &h)));
                let db = 0.035 * (f64::from(e.aux) - sigmoid(dot(&self.b, &h)));
                for (i, &v) in h.iter().enumerate() {
                    if full {
                        if i < 8 {
                            let d = (1. - v * v) * (da * self.a[i] + db * self.b[i]);
                            for (w, x) in self.w[i].iter_mut().zip(e.x.into_iter().chain([1.])) {
                                *w += d * x
                            }
                        }
                        self.b[i] += db * v;
                    }
                    self.a[i] += da * v;
                }
            }
        }
    }
    pub fn errors(&self, data: &[Example]) -> usize {
        data.iter()
            .filter(|e| (self.logits(e)[0] >= 0.) != e.y)
            .count()
    }
    pub fn params(&self) -> Vec<f64> {
        self.w
            .iter()
            .flatten()
            .chain(&self.a)
            .chain(&self.b)
            .chain(&self.residual)
            .copied()
            .collect()
    }
    pub fn change(&self, base: &Self) -> (usize, f64) {
        let d: Vec<_> = self
            .params()
            .iter()
            .zip(base.params())
            .map(|(a, b)| a - b)
            .collect();
        (
            d.iter().filter(|v| v.abs() > 1e-12).count(),
            dot_slice(&d).sqrt(),
        )
    }
    pub fn ridge(&self, examples: &[Example], protect: &[Example]) -> [f64; 9] {
        let mut a = [[0.; 10]; 9];
        for (i, row) in a.iter_mut().enumerate() {
            row[i] = 1.;
        }
        for (data, weight) in [(examples, 1.), (protect, 4.)] {
            for e in data {
                let h = self.h(e);
                let target = if weight == 1. {
                    3. * sign(e.y) - self.logits(e)[0]
                } else {
                    0.
                };
                for (row, x) in a.iter_mut().zip(h) {
                    for (v, y) in row.iter_mut().zip(h.into_iter().chain([target])) {
                        *v += weight * x * y
                    }
                }
            }
        }
        // Positive definite ridge system. Eliminate one normalized pivot at a time.
        for i in 0..9 {
            let pivot = a[i][i];
            for x in &mut a[i] {
                *x /= pivot
            }
            let source = a[i];
            for (j, row) in a.iter_mut().enumerate() {
                if j != i {
                    let f = row[i];
                    for (x, y) in row.iter_mut().zip(source) {
                        *x -= f * y
                    }
                }
            }
        }
        a.map(|row| row[9])
    }
}
fn dot_slice(d: &[f64]) -> f64 {
    d.iter().map(|x| x * x).sum()
}
pub fn conflict(net: &Net, data: &[Example]) -> bool {
    let states: Vec<_> = data.iter().map(|e| (net.h(e), e.y)).collect();
    states
        .iter()
        .enumerate()
        .any(|(i, (x, y))| states[..i].iter().any(|(h, z)| x == h && y != z))
}
pub fn variants(base: &Net, data: &[Example], protected: &[Example]) -> Vec<(&'static str, Net)> {
    let mut list = vec![("original", base.clone())];
    let mut grid = base.clone();
    grid.a[8] += (-12..=12)
        .min_by_key(|&i| {
            data.iter()
                .filter(|e| (base.logits(e)[0] + i as f64 / 4. >= 0.) != e.y)
                .count()
        })
        .unwrap() as f64
        / 4.;
    list.push(("threshold", grid));
    let mut bias = base.clone();
    bias.a[8] += data
        .iter()
        .map(|e| 3. * sign(e.y) - base.logits(e)[0])
        .sum::<f64>()
        / data.len() as f64;
    list.push(("bias", bias));
    let delta = base.ridge(data, protected);
    let j = (0..9)
        .max_by(|&j, &k| delta[j].abs().total_cmp(&delta[k].abs()))
        .unwrap();
    let mut sparse = base.clone();
    sparse.a[j] += delta[j];
    list.push(("sparse", sparse));
    let mut merged = base.clone();
    for (a, b) in merged.a.iter_mut().zip(delta) {
        *a += b
    }
    list.push(("ridge", merged));
    let mut adapter = base.clone();
    adapter.residual = delta;
    list.push(("adapter", adapter));
    for name in ["head", "full", "replay"] {
        let mut model = base.clone();
        let mut batch = data.to_vec();
        if name == "replay" {
            batch.extend_from_slice(protected)
        }
        model.train(&batch, 16, name == "full");
        list.push((name, model));
    }
    list
}
pub fn aux_changes(base: &Net, n: &Net, data: &[Example]) -> usize {
    data.iter()
        .filter(|e| (base.logits(e)[1] >= 0.) != (n.logits(e)[1] >= 0.))
        .count()
}
pub fn choose(base: &Net, list: &[(&str, Net)], cal: &[Example], keep: &[Example]) -> usize {
    let ceiling = base.errors(keep);
    list.iter()
        .enumerate()
        .filter(|(_, (_, n))| {
            n.errors(keep) <= ceiling && aux_changes(base, n, keep) + aux_changes(base, n, cal) == 0
        })
        .min_by_key(|(_, (_, n))| (n.errors(cal), n.change(base).0))
        .unwrap()
        .0
}
pub fn run(seed: u64) -> Value {
    let train: Vec<_> = (0..384).map(|i| sample(seed, i, true)).collect();
    let mut orig = Net::init(seed);
    orig.train(&train, 32, true);
    let mut out = json!({});
    for env in [
        "fp",
        "fn",
        "spurious",
        "calibration",
        "rare",
        "corrupt",
        "drift",
        "conflict",
        "loss",
    ] {
        let mut base = orig.clone();
        match env {
            "fp" => base.a[8] += 2.,
            "fn" => base.a[8] -= 2.,
            "corrupt" => base.a[0] *= -1.,
            _ => (),
        }
        let make = |start: usize, n: usize, affected: bool| {
            let mut v: Vec<_> = (start..start + n)
                .map(|i| {
                    let mut e = sample(seed, i, !affected);
                    if affected {
                        e.x[2] = -sign(e.y);
                        match env {
                            "calibration" if e.x[1] > 0. => e.offset = 1.,
                            "rare" => e.x[0] *= 0.149,
                            "drift" => e.x[2] *= -1.,
                            "loss" => e.x = [0.; 4],
                            _ => (),
                        }
                    }
                    e
                })
                .collect();
            if affected && env == "conflict" {
                v[1] = v[0];
                v[1].y = !v[0].y
            }
            v
        };
        let data = make(1000, 32, true);
        let protected = make(2000, 32, false);
        let cal = make(3000, 32, true);
        let keep = make(4000, 32, false);
        let start = Instant::now();
        let limited = conflict(&base, &data);
        let list = variants(&base, &data, &protected);
        let winner = if limited {
            0
        } else {
            choose(&base, &list, &cal, &keep)
        };
        let repair_ns = start.elapsed().as_nanos() as u64;
        let test = make(5000, 256, true);
        let ordinary = make(6000, 256, false);
        let mut stress = make(7000, 128, false);
        for e in &mut stress {
            for x in &mut e.x {
                *x *= 2.
            }
        }
        let mut metrics = json!({});
        for (name, n) in &list {
            let now = Instant::now();
            let errors = std::hint::black_box(n.errors(&test));
            let ns = now.elapsed().as_nanos() as u64;
            metrics[name] = json!({"errors":errors,"ordinary":n.errors(&ordinary),"aux":aux_changes(&base,n,&ordinary)+aux_changes(&base,n,&test),"stress":n.errors(&stress),"change":n.change(&base),"rank":usize::from(n.a!=base.a||n.residual!=base.residual),"ns":ns});
        }
        out[env] = json!({"choice":list[winner].0,"limited":limited,"methods":metrics,"base":base,"edited":list[winner].1,"repair_ns":repair_ns});
    }
    out
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn residual_and_merged_heads_agree() {
        let data: Vec<_> = (0..40).map(|i| sample(72, i, false)).collect();
        let base = Net::init(13);
        let before = base.params();
        let models = variants(&base, &data[..16], &data[16..]);
        let find = |label| &models.iter().find(|x| x.0 == label).unwrap().1;
        for i in 90..160 {
            let e = sample(72, i, false);
            let a = find("adapter").logits(&e);
            let b = find("ridge").logits(&e);
            assert!((a[0] - b[0]).abs() < 1e-10);
            assert_eq!(a[1], base.logits(&e)[1])
        }
        assert_eq!(before, base.params());
    }
    #[test]
    fn identical_evidence_opposite_labels() {
        let e = sample(42, 0, true);
        let n = Net::init(1);
        assert!(!conflict(&n, &[e, e]));
        assert!(conflict(&n, &[e, Example { y: !e.y, ..e }]));
    }
}
