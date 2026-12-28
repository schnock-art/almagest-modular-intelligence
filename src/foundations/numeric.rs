use super::{R, Value, Value::*};
use crate::a1::{Space, Unit};
use geo::{Area as GeoArea, Validation};
use nalgebra::DVector;

fn normalized(v: &[f64]) -> R<DVector<f64>> {
    let scale = v.iter().map(|x| x.abs()).fold(0., f64::max);
    if scale == 0. {
        return Err("undefined");
    }
    Ok(DVector::from_iterator(v.len(), v.iter().map(|x| x / scale)).normalize())
}
pub(super) fn apply(op: &str, args: &[&Value]) -> R<Value> {
    match args {
        [Anchors((s, x)), Anchors((t, y))] if s == t && x.len() == y.len() => Ok(Similarity(
            normalized(x)?.dot(&normalized(y)?).clamp(-1., 1.),
        )),
        [Distribution(p)] => Ok(Bits(
            -p.iter()
                .filter(|&&x| x > 0.)
                .map(|x| x * x.log2())
                .sum::<f64>(),
        )),
        [Costs((s, x)), Costs((t, y))] if s == t && x.len() == y.len() => Ok(Truth(
            (x != y && x.iter().zip(y).all(|(a, b)| a <= b)).into(),
        )),
        [Reading((s, x)), Reading((t, y)), Reading((u, e))] if s == t && s == u && *e >= 0. => {
            Ok(Truth(((x - y).abs() <= *e).into()))
        }
        [Count(a), Count(b)] => {
            if *b == 0 {
                Err("undefined")
            } else {
                Ok(Reading((
                    Space {
                        frame: 0,
                        unit: Unit::Count,
                    },
                    f64::from(*a) / f64::from(*b),
                )))
            }
        }
        [Samples((s, v))] => {
            let mut sum = 0.;
            let mut den = 0.;
            for [x, w] in v {
                if *w < 0. {
                    return Err("invalid");
                }
                sum += x * w;
                den += w;
            }
            if den == 0. {
                return Err("undefined");
            }
            Ok(Reading((*s, sum / den)))
        }
        [Polygon((s, p))] if matches!(s.unit, Unit::Pixel | Unit::Mm) => {
            if p.len() < 3 {
                return Err("undefined");
            }
            let poly = geo::Polygon::new(geo::LineString::from(p.clone()), vec![]);
            if !poly.is_valid() || poly.unsigned_area() == 0. {
                return Err("invalid");
            }
            if op == "area" {
                Ok(Area((*s, poly.unsigned_area())))
            } else {
                Ok(Reading((
                    *s,
                    p.iter()
                        .zip(p.iter().cycle().skip(1))
                        .map(|(a, b)| (a[0] - b[0]).hypot(a[1] - b[1]))
                        .sum(),
                )))
            }
        }
        _ => Err("incompatible"),
    }
}
