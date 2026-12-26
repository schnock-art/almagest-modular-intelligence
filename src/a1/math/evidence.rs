use super::*;
use statrs::{
    distribution::{ContinuousCDF, StudentsT},
    statistics::Statistics,
};
// A rounded endpoint would assert impossible or certain evidence.
fn mass(x: f64, y: f64) -> R<f64> {
    let value = x * y;
    if value == 0. && x > 0. && y > 0. {
        return Err(UNSTABLE);
    }
    Ok(value)
}
fn conditional(yes: f64, no: f64) -> R<f64> {
    if yes + no == 0. {
        return Err(EMPTY);
    }
    let p = yes / (yes + no);
    if (p == 0. && yes > 0.) || (p == 1. && no > 0.) {
        return Err(UNSTABLE);
    }
    Ok(p)
}
fn stats(f: Function, a: &Args<'_>) -> R<Out> {
    use Function::*;
    let x = a.vector(0).1;
    let mean = x.mean();
    if f == Mean {
        return real(Unit::Count, mean);
    }
    if f == Median {
        let mut s = x.to_vec();
        s.sort_by(f64::total_cmp);
        return real(Unit::Count, (s[s.len() / 2] + s[(s.len() - 1) / 2]) / 2.);
    }
    if x.len() < 2 {
        return Err(EMPTY);
    }
    let var = x.variance();
    if f == SampleVariance {
        return real(Unit::Count, var);
    }
    if f == Mean95 {
        if var <= 0. {
            return Err(UNSTABLE);
        }
        let t = StudentsT::new(0., 1., (x.len() - 1) as f64).map_err(|_| DOMAIN)?;
        let radius = t.inverse_cdf(0.975) * (var / x.len() as f64).sqrt();
        if !radius.is_finite() {
            return Err(UNSTABLE);
        }
        return Ok(Data::Estimate {
            mean,
            lo: mean - radius,
            hi: mean + radius,
        }
        .into());
    }
    let y = a.vector(1).1;
    let cov = x.covariance(y);
    if f == Covariance {
        return real(Unit::Count, cov);
    }
    if var <= 0. {
        return Err(UNSTABLE);
    }
    if f == Correlation {
        let other = y.variance();
        if other <= 0. {
            return Err(UNSTABLE);
        }
        return real(Unit::Count, cov / var.sqrt() / other.sqrt());
    }
    let slope = cov / var;
    let intercept = y.mean() - mean * slope;
    if !(finite(slope) && finite(intercept)) {
        return Err(UNSTABLE);
    }
    Ok(Data::Fit { intercept, slope }.into())
}
pub(super) fn eval(f: Function, a: &Args<'_>) -> R<Out> {
    use Function::*;
    Ok(match f {
        IntervalSub | IntervalMul => {
            let (Value::Interval(x), Value::Interval(y)) = (a.value(0), a.value(1)) else {
                unreachable!()
            };
            let result = if let (Some(x), Some(y)) = (x, y) {
                let narrow = |z: i128| i64::try_from(z).map_err(|_| OVERFLOW);
                let (lo, hi) = if f == IntervalSub {
                    (x.lo as i128 - y.hi as i128, x.hi as i128 - y.lo as i128)
                } else {
                    let vals = [x.lo, x.hi].map(|i| [y.lo, y.hi].map(|j| i as i128 * j as i128));
                    (
                        *vals.iter().flatten().min().unwrap(),
                        *vals.iter().flatten().max().unwrap(),
                    )
                };
                Some(Bounds {
                    lo: narrow(lo)?,
                    hi: narrow(hi)?,
                })
            } else {
                None
            };
            Out::Core(Value::Interval(result))
        }
        RealAbove => Truth::from(a.real(0) > a.real(1)).into(),
        Expectation | Variance => {
            let Data::Law(l) = a.data(0) else {
                unreachable!()
            };
            let mean = l.iter().map(|[x, p]| x * p).sum::<f64>();
            return real(
                Unit::Count,
                if f == Expectation {
                    mean
                } else {
                    l.iter().map(|[x, p]| (x - mean).powi(2) * p).sum()
                },
            );
        }
        Conditional => {
            let Data::Joint([_, b, _, ab]) = *a.data(0) else {
                unreachable!()
            };
            return real(Unit::Count, conditional(ab, b)?);
        }
        Probability | Bayes | IndependentAnd => {
            let Data::Chance { p, sources, group } = *a.data(0) else {
                unreachable!()
            };
            if f == Probability {
                return real(Unit::Count, p);
            }
            let (q, more, next) = match *a.data(1) {
                Data::Chance {
                    p: q,
                    sources: more,
                    group: g,
                } => {
                    if group == 0 || g != group {
                        return Err((Status::Refused, "independence_required"));
                    }
                    (mass(p, q)?, more, g)
                }
                Data::Likelihood { yes, no, source } => {
                    (conditional(mass(p, yes)?, mass(1. - p, no)?)?, source, 0)
                }
                _ => unreachable!(),
            };
            if sources & more != 0 {
                return Err((Status::Refused, "evidence_reuse"));
            }
            Data::Chance {
                p: q,
                sources: sources | more,
                group: next,
            }
            .into()
        }
        Before | Overlap => {
            let (Data::Span(x), Data::Span(y)) = (a.data(0), a.data(1)) else {
                unreachable!()
            };
            Truth::from(if f == Before {
                x[1] < y[0]
            } else {
                x[0] <= y[1] && y[0] <= x[1]
            })
            .into()
        }
        Change | RateOf | Transitions => {
            let Data::Series(v) = a.data(0) else {
                unreachable!()
            };
            if v.len() < 2 {
                return Err(EMPTY);
            }
            let [t, x] = v[0];
            let [u, y] = v[v.len() - 1];
            let delta = y as i128 - x as i128;
            match f {
                Change => integer(i64::try_from(delta).map_err(|_| OVERFLOW)?),
                RateOf => Data::Rate(1000. * delta as f64 / (u as i128 - t as i128) as f64).into(),
                _ => integer(v.windows(2).filter(|w| w[0][1] != w[1][1]).count() as i64),
            }
        }
        _ => return stats(f, a),
    })
}
