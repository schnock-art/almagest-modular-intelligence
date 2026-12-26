//! Bounded A1.1 numerical ports. All crate-specific values stay behind this boundary.
use super::{Bounds, Kind, Op, Request, Space, Status, Truth, Unit, Value};
use serde::{Deserialize, Serialize};
mod catalogue;
mod evidence;
mod exact;
mod linear;
mod network;
mod spatial;
pub use catalogue::{Entry, Function, Registry};
pub type Fault = (Status, &'static str);
type R<T> = Result<T, Fault>;
const PORT: Fault = (Status::Incompatible, "math_ports");
const LIMIT: Fault = (Status::Exhausted, "math_limit");
const UNSTABLE: Fault = (Status::Unstable, "numerical_condition");
const EMPTY: Fault = (Status::Insufficient, "insufficient_data");
const DOMAIN: Fault = (Status::Invalid, "domain");
const NONE: Fault = (Status::Impossible, "no_solution");
const OVERFLOW: Fault = (Status::Failed, "overflow");
pub type Fraction = [i64; 2];
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case", deny_unknown_fields)]
pub enum Data {
    Rational(Fraction),
    Polynomial(Vec<Fraction>),
    Domain(Vec<i64>),
    Real(Unit, f64),
    Radians(f64),
    Vector(Space, Vec<f64>),
    Matrix {
        rows: u16,
        cols: u16,
        values: Vec<f64>,
    },
    Polygon(Space, Vec<[f64; 2]>),
    Network {
        nodes: u16,
        directed: bool,
        edges: Vec<[u32; 3]>,
    },
    Pair([u16; 2]),
    Law(Vec<[f64; 2]>),
    Joint([f64; 4]),
    Chance {
        p: f64,
        sources: u64,
        group: u32,
    },
    Likelihood {
        yes: f64,
        no: f64,
        source: u64,
    },
    Series(Vec<[i64; 2]>),
    Span([i64; 2]),
    // Result-only structured ports. Never accepted as unverified literals.
    Roots(Vec<f64>),
    Parts {
        left: Vec<f64>,
        right: Vec<f64>,
        n: usize,
    },
    Route {
        nodes: Vec<u32>,
        cost: u64,
    },
    Groups(Vec<Vec<u32>>),
    Order(Vec<u32>),
    Tree(Vec<[u32; 3]>),
    Pairs(Vec<[u32; 2]>),
    Fit {
        intercept: f64,
        slope: f64,
    },
    Estimate {
        mean: f64,
        lo: f64,
        hi: f64,
    },
    Rate(f64),
    Envelope([[f64; 2]; 2]),
}
#[derive(Clone, Copy, Debug, Serialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum Type {
    Rational,
    Polynomial,
    Domain,
    Real(Unit),
    Radians,
    Vector(Space, u16),
    Matrix(u16, u16),
    Polygon(Space),
    Network(u16, bool),
    Pair(u16, u16),
    Law,
    Joint,
    Chance,
    Likelihood,
    Series,
    Span,
    Roots,
    Parts,
    Route,
    Groups,
    Order,
    Tree,
    Pairs,
    Fit,
    Estimate,
    Rate,
    Envelope(Space),
}
fn check(ok: bool) -> R<()> {
    if ok { Ok(()) } else { Err(DOMAIN) }
}
fn finite(x: f64) -> bool {
    x.is_finite() && x.abs() <= 1e100
}
fn prob(x: f64) -> bool {
    (0.0..=1.0).contains(&x)
}
fn size(len: usize, max: usize) -> R<()> {
    if len > max {
        return Err(LIMIT);
    }
    if len == 0 {
        return Err(EMPTY);
    }
    Ok(())
}
impl Data {
    pub fn port(&self) -> R<Type> {
        use Data::*;
        Ok(match self {
            Rational([_, d]) => {
                check(*d > 0)?;
                Type::Rational
            }
            Polynomial(c) => {
                size(c.len(), 17)?;
                check(c.iter().all(|v| v[1] > 0))?;
                Type::Polynomial
            }
            Domain(d) => {
                if d.len() > 256 {
                    return Err(LIMIT);
                }
                check(d.windows(2).all(|p| p[0] < p[1]))?;
                Type::Domain
            }
            Radians(x) => {
                check(finite(*x))?;
                Type::Radians
            }
            Real(u, x) => {
                check(finite(*x))?;
                Type::Real(*u)
            }
            Vector(s, x) => {
                size(x.len(), 4096)?;
                check(s.unit != Unit::MilliC && x.iter().all(|v| finite(*v)))?;
                Type::Vector(*s, x.len() as u16)
            }
            Matrix { rows, cols, values } => {
                size(*rows as usize, 32)?;
                size(*cols as usize, 32)?;
                check(
                    values.len() == *rows as usize * *cols as usize
                        && values.iter().all(|v| finite(*v)),
                )?;
                Type::Matrix(*rows, *cols)
            }
            Polygon(s, x) => {
                size(x.len(), 64)?;
                check(
                    x.len() >= 3
                        && matches!(s.unit, Unit::Pixel | Unit::Mm)
                        && x.iter().flatten().all(|v| v.abs() <= 1e9),
                )?;
                spatial::validate(x)?;
                Type::Polygon(*s)
            }
            Network {
                nodes,
                directed,
                edges,
            } => {
                size(*nodes as usize, 64)?;
                if edges.len() > 512 {
                    return Err(LIMIT);
                }
                let mut seen = [0u64; 64];
                for &[a, b, _] in edges {
                    check(a != b && a < *nodes as u32 && b < *nodes as u32)?;
                    check(seen[a as usize] & (1 << b) == 0)?;
                    seen[a as usize] |= 1 << b;
                    if !directed {
                        seen[b as usize] |= 1 << a;
                    }
                }
                Type::Network(*nodes, *directed)
            }
            Pair([a, b]) => Type::Pair(*a, *b),
            Law(x) => {
                size(x.len(), 256)?;
                check(
                    x.iter().all(|[v, p]| finite(*v) && prob(*p))
                        && (x.iter().map(|v| v[1]).sum::<f64>() - 1.).abs() <= 1e-12,
                )?;
                Type::Law
            }
            Joint(x) => {
                check(x.iter().all(|v| prob(*v)) && (x.iter().sum::<f64>() - 1.).abs() <= 1e-12)?;
                Type::Joint
            }
            Chance { p, sources, .. } => {
                check(prob(*p) && sources.count_ones() == 1)?;
                Type::Chance
            }
            Likelihood { yes, no, source } => {
                check(prob(*yes) && prob(*no) && source.count_ones() == 1)?;
                Type::Likelihood
            }
            Series(x) => {
                size(x.len(), 1024)?;
                check(x.windows(2).all(|p| p[0][0] < p[1][0]))?;
                Type::Series
            }
            Span([a, b]) => {
                check(a <= b)?;
                Type::Span
            }
            _ => return Err((Status::Unsupported, "result_only")),
        })
    }
}
pub(super) fn infer(f: Function, k: &[Kind]) -> R<Kind> {
    use Function::*;
    use Kind::{Interval as I, Math as M, Truth as T};
    use Type::*;
    let count = Unit::Count;
    Ok(match (f, k) {
        (Implies | Iff, [T, T]) => T,
        (ForAll | Exists, [M(Domain), M(Polynomial)]) | (Consistent, [M(Domain)]) => T,
        (SolveLe, [M(Domain), M(Polynomial)]) | (Common, [M(Domain), M(Domain)]) => M(Domain),
        (Singleton, [I(Unit::Count)]) => M(Rational),
        (RatAdd | RatMul | RatDiv, [M(Rational), M(Rational)])
        | (Substitute, [M(Polynomial), M(Rational)]) => M(Rational),
        (RatLess, [M(Rational), M(Rational)]) => T,
        (PolyAdd | PolyMul, [M(Polynomial), M(Polynomial)])
        | (Canonical | Derivative, [M(Polynomial)]) => M(Polynomial),
        (RootsReal, [M(Polynomial)]) => M(Roots),
        (Quadrature, [M(Polynomial), M(Rational), M(Rational)]) => M(Real(count)),
        (Integrate | Minimize, [M(Polynomial), M(Rational), M(Rational)]) => M(Rational),
        (VecAdd | VecSub | Project, [M(Vector(s, n)), M(Vector(t, m))]) if s == t && n == m => k[0],
        (Cross, [M(Vector(s, 3)), M(Vector(t, 3))]) if s == t && s.unit == count => k[0],
        (Dot, [M(Vector(s, n)), M(Vector(t, m))]) if s == t && n == m && s.unit == count => {
            M(Real(count))
        }
        (Norm, [M(Vector(s, _))]) => M(Real(s.unit)),
        (Euclidean, [M(Vector(s, n)), M(Vector(t, m))]) if s == t && n == m => M(Real(s.unit)),
        (Angle, [M(Vector(s, n)), M(Vector(t, m))]) if s == t && n == m => M(Radians),
        (Scale, [M(Vector(..)), M(Real(Unit::Count))]) => k[0],
        (RealAbove, [M(Real(u)), M(Real(v))]) if u == v => T,
        (MatAdd, [M(Matrix(..)), M(Matrix(..))]) if k[0] == k[1] => k[0],
        (MatMul, [M(Matrix(a, b)), M(Matrix(c, d))]) if b == c => M(Matrix(*a, *d)),
        (Transpose, [M(Matrix(a, b))]) => M(Matrix(*b, *a)),
        (Det, [M(Matrix(a, b))]) if a == b => M(Real(count)),
        (Inverse, [M(Matrix(a, b))]) if a == b => k[0],
        (Qr | Eigen, [M(Matrix(a, b))]) if a == b => M(Parts),
        (SolveLinear, [M(Matrix(a, b)), M(Vector(_, n))]) if a == b && a == n => k[1],
        (Apply, [M(Matrix(a, b)), M(Vector(s, n))]) if b == n => M(Vector(*s, *a)),
        (Coordinates, [Kind::Point(s)]) => M(Vector(*s, 2)),
        (Rotate, [M(Vector(_, 2)), M(Radians)]) => k[0],
        (Reframe, [M(Vector(s, 2)), M(Vector(t, 2)), M(Radians)]) if s.unit == t.unit => k[1],
        (InPolygon, [M(Polygon(s)), M(Vector(t, 2))]) if s == t => T,
        (BoxOf, [M(Polygon(s))]) => M(Envelope(*s)),
        (SegmentHit, [M(Vector(_, 2)), _, _, _]) if k.iter().all(|x| *x == k[0]) => T,
        (LineDistance, [M(Vector(s, 2)), _, _]) if k.iter().all(|x| *x == k[0]) => M(Real(s.unit)),
        (PlaneDistance, [M(Vector(s, 3)), _, M(Vector(t, 3))])
            if k[1] == k[0] && s.frame == t.frame && t.unit == count =>
        {
            M(Real(s.unit))
        }
        (Shortest | Flow, [M(Network(n, d)), M(Pair(a, b))]) if a < n && b < n => {
            if f == Flow {
                if !d || a == b {
                    return Err(PORT);
                }
                I(count)
            } else {
                M(Route)
            }
        }
        (Cost, [M(Route)]) => I(count),
        (Components, [M(Network(..))]) => M(Groups),
        (Topo, [M(Network(_, true))]) => M(Order),
        (Spanning, [M(Network(_, false))]) => M(Tree),
        (Matching, [M(Network(_, false))]) => M(Pairs),
        (WeightedCycle, [M(Network(..))]) => T,
        (IntervalSub, [I(u), I(v)]) if u == v && *u != Unit::MilliC => I(*u),
        (IntervalMul, [I(Unit::Count), I(Unit::Count)]) => I(count),
        (Expectation | Variance, [M(Law)])
        | (Conditional, [M(Joint)])
        | (Probability, [M(Chance)]) => M(Real(count)),
        (Bayes, [M(Chance), M(Likelihood)]) | (IndependentAnd, [M(Chance), M(Chance)]) => M(Chance),
        (Mean | SampleVariance | Median, [M(Vector(s, _))]) if s.unit == count => M(Real(count)),
        (Mean95, [M(Vector(s, _))]) if s.unit == count => M(Estimate),
        (Covariance | Correlation | Regression, [M(Vector(s, _)), _])
            if s.unit == count && k[0] == k[1] =>
        {
            if f == Regression {
                M(Fit)
            } else {
                M(Real(count))
            }
        }
        (Before | Overlap, [M(Span), M(Span)]) => T,
        (Change, [M(Series)]) => I(count),
        (RateOf, [M(Series)]) => M(Rate),
        (Transitions, [M(Series)]) => I(count),
        _ => return Err(PORT),
    })
}

pub(super) enum Out {
    Core(Value),
    New(Data),
}
impl From<Data> for Out {
    fn from(x: Data) -> Self {
        Self::New(x)
    }
}
impl From<Truth> for Out {
    fn from(x: Truth) -> Self {
        Self::Core(Value::Truth(x))
    }
}
fn real(unit: Unit, x: f64) -> R<Out> {
    if !finite(x) {
        return Err(UNSTABLE);
    }
    Ok(Data::Real(unit, x).into())
}
fn integer(x: i64) -> Out {
    Out::Core(Value::Interval(Some(Bounds { lo: x, hi: x })))
}
struct Args<'a> {
    kinds: &'a [Kind],
    request: &'a Request,
    values: &'a [Value],
    objects: &'a [Data],
    args: &'a [usize],
}
impl Args<'_> {
    fn value(&self, j: usize) -> Value {
        self.values[self.args[j]]
    }
    fn data(&self, j: usize) -> &Data {
        match self.value(j) {
            Value::Input(i) => match &self.request.steps[i] {
                Op::Input { data } => data,
                _ => unreachable!(),
            },
            Value::Object(i) => &self.objects[i],
            _ => unreachable!(),
        }
    }
    fn vector(&self, j: usize) -> (Space, &[f64]) {
        let Data::Vector(s, v) = self.data(j) else {
            unreachable!()
        };
        (*s, v)
    }
    fn real(&self, j: usize) -> f64 {
        let Data::Real(_, v) = self.data(j) else {
            unreachable!()
        };
        *v
    }
}
pub(super) fn apply(
    f: Function,
    kinds: &[Kind],
    request: &Request,
    values: &[Value],
    objects: &[Data],
    args: &[usize],
) -> R<Out> {
    let a = Args {
        kinds,
        request,
        values,
        objects,
        args,
    };
    match f.family() {
        "logic" | "algebra" | "calculus" => exact::eval(f, &a),
        "linear" => linear::eval(f, &a),
        "geometry" => spatial::eval(f, &a),
        "graph" => network::eval(f, &a),
        _ => evidence::eval(f, &a),
    }
}
