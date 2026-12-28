use super::{R, Value};
use crate::a1::Truth::{self as T, *};
use serde::{Deserialize, Serialize};
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub enum Curve {
    Triangle([f64; 3]),
    Trapezoid([f64; 4]),
    Gaussian([f64; 2]),
    Sigmoid([f64; 2]),
    Linear(Vec<[f64; 2]>),
}
pub fn degree(x: f64) -> bool {
    (0.0..=1.).contains(&x)
}
impl Curve {
    pub(super) fn valid(&self) -> bool {
        let ordered =
            |x: &[f64]| x.iter().all(|v| v.abs() <= 1e30) && x.windows(2).all(|p| p[0] < p[1]);
        match self {
            Self::Triangle(x) => ordered(x),
            Self::Trapezoid(x) => ordered(x),
            Self::Gaussian([c, w]) => c.is_finite() && w.is_finite() && *w > 0.,
            Self::Sigmoid([c, w]) => c.is_finite() && w.is_finite() && *w != 0.,
            Self::Linear(x) => {
                (2..=64).contains(&x.len())
                    && x.iter().all(|[a, b]| a.abs() <= 1e30 && degree(*b))
                    && x.windows(2).all(|p| p[0][0] < p[1][0])
            }
        }
    }
    fn at(&self, x: f64) -> f64 {
        let trap = |a: f64, b: f64, c: f64, d: f64| {
            ((x - a) / (b - a)).min((d - x) / (d - c)).clamp(0., 1.)
        };
        match self {
            Self::Triangle([a, b, c]) => trap(*a, *b, *b, *c),
            Self::Trapezoid([a, b, c, d]) => trap(*a, *b, *c, *d),
            Self::Gaussian([c, w]) => (-0.5 * ((x - c) / w).powi(2)).exp(),
            Self::Sigmoid([c, w]) => 1. / (1. + (-w * (x - c)).exp()),
            Self::Linear(p) => {
                if x <= p[0][0] {
                    return p[0][1];
                }
                for s in p.windows(2) {
                    let [[a, b], [c, d]] = [s[0], s[1]];
                    if x <= c {
                        return (b + (x - a) / (c - a) * (d - b)).clamp(0., 1.);
                    }
                }
                p[p.len() - 1][1]
            }
        }
    }
}
pub fn combine(op: &str, a: f64, b: f64) -> R<f64> {
    if !degree(a) || !degree(b) {
        return Err("invalid");
    }
    Ok(match op {
        "minimum" => a.min(b),
        "maximum" => a.max(b),
        "product" => a * b,
        "sum_or" => (a + b - a * b).clamp(0., 1.),
        "luk_and" => (a + b - 1.).max(0.),
        "luk_or" => (a + b).min(1.),
        "residuum" => (1. - a + b).min(1.),
        _ => return Err("unsupported"),
    })
}
pub(super) fn apply(op: &str, args: &[&Value]) -> R<Value> {
    use Value::*;
    let or = |a: T, b: T| a.negate().and(b.negate()).negate();
    match args {
        [Reading((s, x)), Curve((t, c))] if s == t => Ok(Grade(Some(c.at(*x)))),
        [Grade(x)] => Ok(Grade(x.map(|v| 1. - v))),
        [Grade(x), Exponent(p)] => Ok(Grade(x.map(|v| v.powf(*p)))),
        [Grade(a), Grade(b)] => match (*a, *b) {
            (Some(x), Some(y)) if op == "cut" => Ok(Truth((x >= y).into())),
            (Some(x), Some(y)) => Ok(Grade(Some(combine(op, x, y)?))),
            _ if op == "cut" => Ok(Truth(Unknown)),
            _ => Ok(Grade(None)),
        },
        [Truth(t), Grade(g)] => match t {
            True => Ok(Grade(*g)),
            False => Err("refused"),
            Unknown => Err("insufficient"),
        },
        [Grades(v), Count(i)] => v.get(*i as usize).copied().map(Grade).ok_or("undefined"),
        [Grades(v), Grades(w)] if v.len() == w.len() => {
            let mut best: f64 = 0.;
            for (x, y) in v.iter().zip(w) {
                match (x, y) {
                    (Some(a), Some(b)) => best = best.max(a.min(*b)),
                    _ => return Ok(Grade(None)),
                }
            }
            Ok(Grade(Some(best)))
        }
        [Truth(a)] => Ok(Truth(a.negate())),
        [Truth(a), Truth(b)] => Ok(Truth(match op {
            "pair" => return Ok(Evidence(vec![*a, *b])),
            "both" => a.and(*b),
            "either" => or(*a, *b),
            "entails" => or(a.negate(), *b),
            "xor" => or(*a, *b).and(a.and(*b).negate()),
            "resolve" => match (a, b) {
                (Unknown, t) | (t, Unknown) => *t,
                _ if a == b => *a,
                _ => return Err("contradiction"),
            },
            _ => return Err("unsupported"),
        })),
        [Evidence(v), Truth(t)] => {
            if v.len() == 64 {
                return Err("exhausted");
            }
            let mut w = v.clone();
            w.push(*t);
            Ok(Evidence(w))
        }
        [Evidence(v)] => Ok(Truth(if op == "all" {
            v.iter().copied().fold(True, T::and)
        } else {
            v.iter().copied().fold(False, or)
        })),
        [Evidence(v), Count(k)] => {
            let lo = v.iter().filter(|&&x| x == True).count() as u16;
            let hi = v.iter().filter(|&&x| x != False).count() as u16;
            Ok(Truth(if hi < *k || op == "exactly" && lo > *k {
                False
            } else if lo >= *k && (op == "at_least" || lo == hi) {
                True
            } else {
                Unknown
            }))
        }
        _ => Err("incompatible"),
    }
}
