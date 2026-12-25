use crate::world::draw;
use serde::Serialize;
use serde_json::{Value, json};
pub type Point = (f64, f64, f64);
#[derive(Clone, Copy, Debug, Serialize)]
pub struct Model {
    basis: usize,
    a: f64,
    b: f64,
}
impl Model {
    pub fn apply(self, x: f64, y: f64) -> f64 {
        if self.basis == 3 {
            return f64::from(x >= self.a);
        }
        self.a * feature(self.basis, x, y) + self.b
    }
}
fn feature(i: usize, x: f64, y: f64) -> f64 {
    [x, y, x * x][i]
}
fn median(mut a: Vec<f64>) -> f64 {
    a.sort_by(f64::total_cmp);
    (a[a.len() / 2] + a[(a.len() - 1) / 2]) / 2.
}
fn fit(data: &[Point], basis: usize, robust: bool) -> Option<Model> {
    let mut slopes = vec![];
    let mut numerator = 0.;
    let mut denominator = 0.;
    for (i, &(x, y, z)) in data.iter().enumerate() {
        for &(u, v, w) in &data[..i] {
            let dx = feature(basis, x, y) - feature(basis, u, v);
            if dx != 0. {
                slopes.push((z - w) / dx);
                numerator += dx * (z - w);
                denominator += dx * dx
            }
        }
    }
    if slopes.is_empty() {
        return None;
    }
    let a = if robust {
        median(slopes)
    } else {
        numerator / denominator
    };
    let offsets: Vec<_> = data
        .iter()
        .map(|&(x, y, z)| z - a * feature(basis, x, y))
        .collect();
    let b = if robust {
        median(offsets)
    } else {
        offsets.iter().sum::<f64>() / data.len() as f64
    };
    Some(Model { basis, a, b })
}
fn grid() -> impl Iterator<Item = (f64, f64)> {
    (-12..=12).flat_map(|x| (-12..=12).map(move |y| (x as f64, y as f64)))
}
pub fn candidates(data: &[Point]) -> Vec<Model> {
    let mut a = vec![];
    for i in 0..3 {
        for robust in [false, true] {
            if let Some(m) = fit(data, i, robust) {
                a.push(m);
                a.push(Model {
                    a: (4. * m.a).round() / 4.,
                    b: (4. * m.b).round() / 4.,
                    ..m
                });
            }
        }
    }
    for h in -4..=4 {
        a.push(Model {
            basis: 3,
            a: h as f64,
            b: 0.,
        })
    }
    a
}
pub fn choose(models: &[Model], data: &[Point], cal: &[Point], upstream: bool) -> Option<Model> {
    if upstream || data.len() < 2 || cal.is_empty() {
        return None;
    }
    let score = |m: Model| {
        let err = |&(x, y, z): &Point| (m.apply(x, y) - z).abs();
        (
            cal.iter().map(err).sum::<f64>() / cal.len() as f64,
            median(data.iter().map(err).collect()),
        )
    };
    let best = *models
        .iter()
        .min_by(|&&a, &&b| score(a).partial_cmp(&score(b)).unwrap())?;
    let (v, t) = score(best);
    if v > 0.1 {
        return None;
    }
    for &m in models {
        let (a, b) = score(m);
        if (a - v).abs() < 1e-10
            && (b - t).abs() < 1e-10
            && grid().any(|(x, y)| (best.apply(x, y) - m.apply(x, y)).abs() > 1e-8)
        {
            return None;
        }
    }
    Some(best)
}
pub fn run(seed: u64) -> Value {
    let mut rows = json!({});
    for kind in 0..8 {
        let truth = |x: f64, y: f64| {
            [
                2. * x + 3.,
                60. * x,
                -y,
                y,
                x / 4.,
                f64::from(x >= 2.),
                x * x,
                -2. * y + 3.,
            ][kind]
        };
        for env in [
            "clean",
            "partial",
            "noisy",
            "outlier",
            "ambiguous",
            "upstream",
        ] {
            let make = |i: usize, x: f64| {
                let (x, y) = if env == "ambiguous" {
                    (1., 1.)
                } else {
                    (x, (draw(seed, i, 1) % 25) as f64 - 12.)
                };
                let noise = match env {
                    "noisy" if i < 100 => {
                        if draw(seed, i, 2).is_multiple_of(2) {
                            0.05
                        } else {
                            -0.05
                        }
                    }
                    "outlier" if i == 0 => 100.,
                    _ => 0.,
                };
                (x + f64::from(env == "upstream"), y, truth(x, y) + noise)
            };
            let data: Vec<_> = (-4..=4)
                .enumerate()
                .filter(|(_, x)| env != "partial" || x % 2 == 0)
                .map(|(i, x)| make(i, x as f64))
                .collect();
            let cal: Vec<_> = [-3., -1., 0., 2., 4.]
                .into_iter()
                .enumerate()
                .map(|(i, x)| make(i + 100, x))
                .collect();
            let all = candidates(&data);
            let choice = choose(
                &all,
                &data,
                &cal,
                data[0].0 != if env == "ambiguous" { 1. } else { -4. },
            );
            let count = |m: Model, held: bool| {
                grid()
                    .filter(|&(x, y)| {
                        (!held || x.abs() > 4.) && (m.apply(x, y) - truth(x, y)).abs() > 1e-8
                    })
                    .count()
            };
            let identity = Model {
                basis: 0,
                a: 1.,
                b: 0.,
            };
            rows[format!("{env}/{kind}")] = json!({"choice":choice,"errors":choice.map(|m|count(m,false)),"held":choice.map(|m|count(m,true)),
 "original":count(identity,true),"ols":count(fit(&data,0,false).unwrap_or(identity),true),"oracle":all.iter().map(|&m|count(m,true)).min(),"hand":0});
        }
    }
    rows
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn no_masking_or_ambiguous_edits() {
        let data = [(-2., 1., -1.), (0., 3., 3.), (2., -1., 7.)];
        let cal = [(1., -3., 5.)];
        let models = candidates(&data);
        assert!(choose(&models, &data, &cal, true).is_none());
        let m = choose(&models, &data, &cal, false).unwrap();
        assert_eq!(m.apply(8., 0.), 19.);
        let ambiguous = [(1., 1., 1.); 4];
        assert!(choose(&candidates(&ambiguous), &ambiguous, &ambiguous, false).is_none());
    }
}
