use super::*;
use geo::{BoundingRect, Intersects, Line, Point, Polygon, Validation};
use nalgebra::{Rotation2, Vector2, Vector3};
fn polygon(v: &[[f64; 2]]) -> Polygon<f64> {
    Polygon::new(v.to_vec().into(), vec![])
}
pub(super) fn validate(v: &[[f64; 2]]) -> R<()> {
    check(v.windows(2).all(|p| p[0] != p[1]) && polygon(v).is_valid())
}
pub(super) fn eval(f: Function, a: &Args<'_>) -> R<Out> {
    use Function::*;
    let xy = |i| Vector2::from_column_slice(a.vector(i).1);
    let xyz = |i| Vector3::from_column_slice(a.vector(i).1);
    let point = |i| Point::new(xy(i).x, xy(i).y);
    let shape = || match a.data(0) {
        Data::Polygon(_, v) => polygon(v),
        _ => unreachable!(),
    };
    match f {
        Coordinates => {
            let Value::Point(xy) = a.value(0) else {
                unreachable!()
            };
            if xy.iter().any(|x| x.unsigned_abs() > 1 << 53) {
                return Err(UNSTABLE);
            }
            let Kind::Point(space) = a.kinds[a.args[0]] else {
                unreachable!()
            };
            linear::vector(space, xy.map(|v| v as f64).to_vec())
        }
        Rotate | Reframe => {
            let i = usize::from(f == Reframe);
            let Data::Radians(theta) = *a.data(i + 1) else {
                unreachable!()
            };
            if theta.abs() > 1e9 {
                return Err(UNSTABLE);
            }
            let mut p = Rotation2::new(theta) * xy(0);
            if i == 1 {
                p += xy(1);
            }
            linear::vector(a.vector(i).0, p.as_slice().to_vec())
        }
        InPolygon => Ok(Truth::from(shape().intersects(&point(1))).into()),
        BoxOf => {
            let b = shape().bounding_rect().ok_or(DOMAIN)?;
            Ok(Data::Envelope([b.min().into(), b.max().into()]).into())
        }
        SegmentHit => {
            if (0..4).any(|i| xy(i).amax() > 1e9) {
                return Err(DOMAIN);
            }
            check(xy(0) != xy(1) && xy(2) != xy(3))?;
            Ok(Truth::from(
                Line::new(point(0), point(1)).intersects(&Line::new(point(2), point(3))),
            )
            .into())
        }
        LineDistance => {
            let d = xy(2) - xy(1);
            if d.norm() < 1e-100 {
                return Err(UNSTABLE);
            }
            real(
                a.vector(0).0.unit,
                d.normalize().perp(&(xy(0) - xy(1))).abs(),
            )
        }
        PlaneDistance => {
            let n = xyz(2);
            if n.norm() < 1e-100 {
                return Err(UNSTABLE);
            }
            real(
                a.vector(0).0.unit,
                (xyz(0) - xyz(1)).dot(&n.normalize()).abs(),
            )
        }
        _ => unreachable!(),
    }
}
