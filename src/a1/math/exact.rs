use super::*;
use num_rational::BigRational as Q;
fn q([a, b]: Fraction) -> Q {
    Q::new(a.into(), b.into())
}
fn integer_q(a: i64) -> Q {
    Q::from_integer(a.into())
}
fn narrow(v: Q) -> R<Fraction> {
    Ok([
        v.numer().try_into().map_err(|_| OVERFLOW)?,
        v.denom().try_into().map_err(|_| OVERFLOW)?,
    ])
}
fn poly(mut c: Vec<Q>) -> R<Out> {
    while c.len() > 1 && c.last() == Some(&integer_q(0)) {
        c.pop();
    }
    if c.len() > 17 {
        return Err(LIMIT);
    }
    if c.is_empty() {
        c.push(integer_q(0))
    }
    Ok(Data::Polynomial(c.into_iter().map(narrow).collect::<R<_>>()?).into())
}
fn at(c: &[Q], x: &Q) -> Q {
    c.iter().rev().fold(integer_q(0), |a, b| a * x + b)
}
fn roots(mut c: Vec<Q>) -> R<Out> {
    while c.last() == Some(&integer_q(0)) {
        c.pop();
    }
    let fp = |x: &Q| -> R<f64> {
        let n: i128 = x.numer().try_into().map_err(|_| UNSTABLE)?;
        let d: i128 = x.denom().try_into().map_err(|_| UNSTABLE)?;
        Ok(n as f64 / d as f64)
    };
    let mut roots = match c.as_slice() {
        [] => return Err((Status::Insufficient, "non_unique")),
        [_] => return Err(NONE),
        [b, a] => vec![fp(&(-b / a))?],
        [d, b, a] => {
            let disc = b * b - integer_q(4) * a * d;
            if disc < integer_q(0) {
                return Err(NONE);
            }
            if disc == integer_q(0) {
                vec![fp(&(-b / (integer_q(2) * a)))?]
            } else {
                let b = fp(b)?;
                let z = -0.5 * (b + fp(&disc)?.sqrt().copysign(b));
                let (r, s) = (z / fp(a)?, fp(d)? / z);
                if (r - s).abs() <= 1e-12 * r.abs().max(s.abs()) {
                    return Err(UNSTABLE);
                }
                vec![r, s]
            }
        }
        _ => return Err((Status::Unsupported, "degree")),
    };
    if !roots.iter().copied().all(finite) {
        return Err(UNSTABLE);
    }
    roots.sort_by(f64::total_cmp);
    Ok(Data::Roots(roots).into())
}
pub(super) fn eval(f: Function, a: &Args<'_>) -> R<Out> {
    use Function::*;
    let truth = |i| match a.value(i) {
        Value::Truth(x) => x,
        _ => unreachable!(),
    };
    let rat = |i| match a.data(i) {
        Data::Rational(x) => q(*x),
        _ => unreachable!(),
    };
    let coeff = |i| match a.data(i) {
        Data::Polynomial(x) => x.iter().copied().map(q).collect::<Vec<_>>(),
        _ => unreachable!(),
    };
    let domain = |i| match a.data(i) {
        Data::Domain(x) => x,
        _ => unreachable!(),
    };
    let rational = |x| Ok(Data::Rational(narrow(x)?).into());
    match f {
        Implies | Iff => {
            let (x, y) = (truth(0), truth(1));
            let imp = x.and(y.negate()).negate();
            Ok(if f == Iff {
                imp.and(y.and(x.negate()).negate())
            } else {
                imp
            }
            .into())
        }
        ForAll | Exists | SolveLe => {
            let c = coeff(1);
            let pred = |x: i64| at(&c, &integer_q(x)) <= integer_q(0);
            let mut iter = domain(0).iter().copied();
            Ok(match f {
                ForAll => Truth::from(iter.all(pred)).into(),
                Exists => Truth::from(iter.any(pred)).into(),
                _ => Data::Domain(iter.filter(|x| pred(*x)).collect()).into(),
            })
        }
        Common => Ok(Data::Domain(
            domain(0)
                .iter()
                .filter(|x| domain(1).binary_search(x).is_ok())
                .copied()
                .collect(),
        )
        .into()),
        Consistent => Ok(Truth::from(!domain(0).is_empty()).into()),
        Singleton => match a.value(0) {
            Value::Interval(Some(b)) if b.lo == b.hi => rational(integer_q(b.lo)),
            _ => Err(EMPTY),
        },
        RatAdd => rational(rat(0) + rat(1)),
        RatMul => rational(rat(0) * rat(1)),
        RatDiv => {
            let b = rat(1);
            if b == integer_q(0) {
                return Err(DOMAIN);
            }
            rational(rat(0) / b)
        }
        RatLess => Ok(Truth::from(rat(0) < rat(1)).into()),
        Substitute => rational(at(&coeff(0), &rat(1))),
        Canonical => poly(coeff(0)),
        PolyAdd => {
            let mut x = coeff(0);
            let y = coeff(1);
            x.resize(x.len().max(y.len()), integer_q(0));
            for (a, b) in x.iter_mut().zip(y) {
                *a += b;
            }
            poly(x)
        }
        PolyMul => {
            let (x, y) = (coeff(0), coeff(1));
            let mut z = vec![integer_q(0); x.len() + y.len() - 1];
            for (i, a) in x.iter().enumerate() {
                for (j, b) in y.iter().enumerate() {
                    z[i + j] += a * b;
                }
            }
            poly(z)
        }
        RootsReal => roots(coeff(0)),
        Derivative => poly(
            coeff(0)
                .into_iter()
                .enumerate()
                .skip(1)
                .map(|(i, x)| x * integer_q(i as i64))
                .collect(),
        ),
        Minimize => {
            let mut c = coeff(0);
            while c.last() == Some(&integer_q(0)) {
                c.pop();
            }
            if c.len() > 3 {
                return Err((Status::Unsupported, "degree"));
            }
            let (lo, hi) = (rat(1), rat(2));
            check(lo <= hi)?;
            if c.len() == 3 && c[2] > integer_q(0) {
                rational((-&c[1] / (integer_q(2) * &c[2])).clamp(lo, hi))
            } else if at(&c, &lo) <= at(&c, &hi) {
                rational(lo)
            } else {
                rational(hi)
            }
        }
        Quadrature => {
            let approx = |i| match a.data(i) {
                Data::Rational([n, d]) => *n as f64 / *d as f64,
                _ => unreachable!(),
            };
            let Data::Polynomial(c) = a.data(0) else {
                unreachable!()
            };
            let rule = gauss_quad::GaussLegendre::new(10.try_into().map_err(|_| DOMAIN)?);
            real(
                Unit::Count,
                rule.integrate(approx(1), approx(2), |x| {
                    c.iter()
                        .rev()
                        .fold(0., |acc, [n, d]| acc * x + *n as f64 / *d as f64)
                }),
            )
        }
        Integrate => {
            let mut c = vec![integer_q(0)];
            c.extend(
                coeff(0)
                    .into_iter()
                    .enumerate()
                    .map(|(i, x)| x / integer_q(i as i64 + 1)),
            );
            rational(at(&c, &rat(2)) - at(&c, &rat(1)))
        }
        _ => unreachable!(),
    }
}
