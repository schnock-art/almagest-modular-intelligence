use super::*;
use nalgebra::{DMatrix as Mat, DVectorView as View, SymmetricEigen, Vector3};
fn rows(m: &Mat<f64>) -> Vec<f64> {
    m.transpose().as_slice().to_vec()
}
fn matrix(m: Mat<f64>) -> R<Out> {
    if !m.iter().copied().all(finite) {
        return Err(UNSTABLE);
    }
    Ok(Data::Matrix {
        rows: m.nrows() as u16,
        cols: m.ncols() as u16,
        values: rows(&m),
    }
    .into())
}
pub(super) fn vector(s: Space, v: Vec<f64>) -> R<Out> {
    if !v.iter().copied().all(finite) {
        return Err(UNSTABLE);
    }
    Ok(Data::Vector(s, v).into())
}
fn parts(x: Mat<f64>, y: Mat<f64>) -> R<Out> {
    if !x.iter().chain(y.iter()).copied().all(finite) {
        return Err(UNSTABLE);
    }
    Ok(Data::Parts {
        left: rows(&x),
        right: rows(&y),
        n: x.nrows(),
    }
    .into())
}
pub(super) fn eval(f: Function, a: &Args<'_>) -> R<Out> {
    use Function::*;
    let mat = |i| match a.data(i) {
        Data::Matrix { rows, cols, values } => {
            Mat::from_row_slice(*rows as usize, *cols as usize, values)
        }
        _ => unreachable!(),
    };
    let v = |i| {
        let (_, x) = a.vector(i);
        View::from_slice(x, x.len())
    };
    if let Data::Vector(s, _) = a.data(0) {
        let x = v(0);
        let result = match f {
            Norm => return real(s.unit, x.iter().fold(0.0_f64, |r, v| r.hypot(*v))),
            Scale => x * a.real(1),
            VecAdd => x + v(1),
            VecSub => x - v(1),
            Euclidean => {
                return real(
                    s.unit,
                    x.iter()
                        .zip(v(1).iter())
                        .fold(0.0_f64, |r, (a, b)| r.hypot(a - b)),
                );
            }
            Dot => return real(Unit::Count, x.dot(&v(1))),
            Cross => {
                return vector(
                    *s,
                    Vector3::from_column_slice(x.as_slice())
                        .cross(&Vector3::from_column_slice(v(1).as_slice()))
                        .as_slice()
                        .to_vec(),
                );
            }
            Angle => {
                let y = v(1);
                if x.norm() < 1e-100 || y.norm() < 1e-100 {
                    return Err(UNSTABLE);
                }
                let theta = x.angle(&y);
                if !theta.is_finite() {
                    return Err(UNSTABLE);
                }
                return Ok(Data::Radians(theta).into());
            }
            Project => {
                let y = v(1);
                if y.norm() < 1e-100 {
                    return Err(UNSTABLE);
                }
                let u = y.normalize();
                return vector(*s, (&u * x.dot(&u)).as_slice().to_vec());
            }
            _ => unreachable!(),
        };
        return vector(*s, result.as_slice().to_vec());
    }
    let x = mat(0);
    match f {
        MatAdd => matrix(x + mat(1)),
        MatMul => matrix(x * mat(1)),
        Transpose => matrix(x.transpose()),
        Apply => vector(a.vector(1).0, (x * v(1)).as_slice().to_vec()),
        Det => real(Unit::Count, x.determinant()),
        Inverse | SolveLinear => {
            let inv = x.clone().try_inverse().ok_or(UNSTABLE)?;
            let condition = x.norm() * inv.norm();
            if !condition.is_finite() || condition > 1e10 {
                return Err(UNSTABLE);
            }
            if f == Inverse {
                return matrix(inv);
            }
            let y = x.lu().solve(&v(1)).ok_or(UNSTABLE)?;
            vector(a.vector(1).0, y.as_slice().to_vec())
        }
        Qr => {
            let (q, r) = x.qr().unpack();
            parts(q, r)
        }
        Eigen => {
            if x != x.transpose() {
                return Err((Status::Unsupported, "symmetric_required"));
            }
            if x.iter().all(|&v| v == 0.) {
                return parts(Mat::identity(x.nrows(), x.ncols()), x);
            }
            let e = SymmetricEigen::try_new(x, 1e-14, 4096).ok_or(UNSTABLE)?;
            parts(e.eigenvectors, Mat::from_diagonal(&e.eigenvalues))
        }
        _ => unreachable!(),
    }
}
