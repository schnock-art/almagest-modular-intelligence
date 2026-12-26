use F::*;
use Truth::{False, True, Unknown};
use Unit::Count;
use ami::a1::{
    math::{Data as D, Function as F, Registry as Catalogue},
    *,
};
use std::collections::HashSet;
const SPACE: Space = Space {
    frame: 7,
    unit: Count,
};
const MM: Space = Space {
    frame: 7,
    unit: Unit::Mm,
};
fn v(x: &[f64]) -> D {
    D::Vector(SPACE, x.to_vec())
}
fn p(x: f64, y: f64) -> D {
    D::Vector(MM, vec![x, y])
}
fn mat(a: &[f64]) -> D {
    D::Matrix {
        rows: 2,
        cols: 2,
        values: a.to_vec(),
    }
}
fn poly(c: &[i64]) -> D {
    D::Polynomial(c.iter().map(|&x| [x, 1]).collect())
}
fn int(x: i64, y: i64) -> Op {
    Op::Interval {
        unit: Count,
        bounds: Some(Bounds { lo: x, hi: y }),
    }
}
fn call(f: F, steps: Vec<Op>) -> Result<serde_json::Value, Error> {
    let mut r = Request {
        schema: "ami.a11.v1".into(),
        domain: "typed.v1".into(),
        observation: "oracle".into(),
        steps,
    };
    r.steps.push(Op::Math {
        function: f,
        args: (0..r.steps.len()).collect(),
    });
    let decoded: Request = serde_json::from_slice(&serde_json::to_vec(&r).unwrap()).unwrap();
    let plan = Catalogue::full().plan(&decoded)?;
    let out = plan.execute()?;
    assert_eq!(out.observation, "oracle");
    let result = match out.answer() {
        Value::Object(i) => serde_json::json!(out.objects[i]),
        other => serde_json::json!(other),
    };
    let again = plan.execute_reusing(out.objects)?;
    assert_eq!(again.values().len(), r.steps.len());
    Ok(result)
}
fn data(f: F, d: Vec<D>) -> Result<serde_json::Value, Error> {
    call(f, d.into_iter().map(|data| Op::Input { data }).collect())
}
fn compare(x: &serde_json::Value, y: &serde_json::Value) {
    use serde_json::Value as J;
    match (x, y) {
        (J::Number(a), J::Number(b)) if a.is_f64() || b.is_f64() => {
            let (a, b) = (a.as_f64().unwrap(), b.as_f64().unwrap());
            assert!((a - b).abs() <= 1e-8 * b.abs().max(1.), "{a} vs {b}")
        }
        (J::Array(a), J::Array(b)) => {
            assert_eq!(a.len(), b.len());
            for (a, b) in a.iter().zip(b) {
                compare(a, b)
            }
        }
        (J::Object(a), J::Object(b)) => {
            assert_eq!(a.len(), b.len());
            for (k, v) in b {
                compare(&a[k], v)
            }
        }
        _ => assert_eq!(x, y),
    }
}
#[test]
fn every_entry() {
    let mut tested = HashSet::new();
    macro_rules! test {
        ($f:ident,$args:expr,$expected:expr) => {{
            assert!(tested.insert($f.entry().id));
            let out = data($f, $args).unwrap();
            compare(&out, &serde_json::json!($expected));
        }};
    }
    macro_rules! mixed {
        ($f:ident,$args:expr,$expected:expr) => {{
            assert!(tested.insert($f.entry().id));
            let out = call($f, $args).unwrap();
            compare(&out, &serde_json::json!($expected));
        }};
    }
    let t = |value| Op::Truth { value };
    mixed!(Implies, vec![t(False), t(Unknown)], Value::Truth(True));
    mixed!(Iff, vec![t(True), t(Unknown)], Value::Truth(Unknown));
    let d = || D::Domain(vec![-2, -1, 0, 1, 2]);
    let f = || poly(&[-1, 0, 1]);
    test!(Exists, vec![d(), f()], Value::Truth(True));
    test!(ForAll, vec![d(), f()], Value::Truth(False));
    test!(Consistent, vec![d()], Value::Truth(True));
    test!(SolveLe, vec![d(), f()], D::Domain(vec![-1, 0, 1]));
    test!(Common, vec![d(), D::Domain(vec![1, 4])], D::Domain(vec![1]));
    let q = |n| D::Rational([n, 1]);
    let pair = || vec![D::Rational([2, 3]), D::Rational([3, 4])];
    mixed!(Singleton, vec![int(7, 7)], q(7));
    test!(RatAdd, pair(), D::Rational([17, 12]));
    test!(RatMul, pair(), D::Rational([1, 2]));
    test!(RatDiv, pair(), D::Rational([8, 9]));
    test!(RatLess, pair(), Value::Truth(True));
    test!(
        Canonical,
        vec![D::Polynomial(vec![[2, 4], [0, 3]])],
        D::Polynomial(vec![[1, 2]])
    );
    test!(Substitute, vec![f(), q(4)], q(15));
    test!(PolyAdd, vec![f(), poly(&[1])], poly(&[0, 0, 1]));
    test!(PolyMul, vec![poly(&[-1, 1]), poly(&[1, 1])], f());
    test!(RootsReal, vec![f()], D::Roots(vec![-1., 1.]));
    test!(Derivative, vec![f()], poly(&[0, 2]));
    test!(Integrate, vec![f(), q(0), q(1)], D::Rational([-2, 3]));
    test!(Quadrature, vec![f(), q(0), q(1)], D::Real(Count, -2. / 3.));
    test!(Minimize, vec![f(), q(-1), q(3)], q(0));
    let x = || v(&[1., 0., 0.]);
    let y = || v(&[0., 1., 0.]);
    let real = |x| D::Real(Count, x);
    let angle = || D::Radians(std::f64::consts::FRAC_PI_2);
    test!(VecAdd, vec![x(), y()], v(&[1., 1., 0.]));
    test!(VecSub, vec![x(), y()], v(&[1., -1., 0.]));
    test!(Scale, vec![x(), real(3.)], v(&[3., 0., 0.]));
    test!(Dot, vec![x(), y()], real(0.));
    test!(Cross, vec![x(), y()], v(&[0., 0., 1.]));
    test!(Norm, vec![p(3., 4.)], D::Real(Unit::Mm, 5.));
    test!(Euclidean, vec![x(), y()], real(2f64.sqrt()));
    test!(Angle, vec![x(), y()], angle());
    test!(Project, vec![v(&[1., 4., 2.]), y()], v(&[0., 4., 0.]));
    let m = || mat(&[1., 2., 3., 4.]);
    test!(MatAdd, vec![m(), m()], mat(&[2., 4., 6., 8.]));
    test!(MatMul, vec![m(), m()], mat(&[7., 10., 15., 22.]));
    test!(Transpose, vec![m()], mat(&[1., 3., 2., 4.]));
    test!(Det, vec![m()], real(-2.));
    test!(Inverse, vec![m()], mat(&[-2., 1., 1.5, -0.5]));
    test!(SolveLinear, vec![m(), v(&[5., 11.])], v(&[1., 2.]));
    test!(Apply, vec![m(), v(&[1., 2.])], v(&[5., 11.]));
    for op in [Qr, Eigen] {
        tested.insert(op.entry().id);
        let z = data(op, vec![mat(&[2., 1., 1., 2.])]).unwrap();
        let D::Parts {
            left: l,
            right: r,
            n,
        } = serde_json::from_value(z).unwrap()
        else {
            panic!()
        };
        assert_eq!(n, 2);
        for i in 0..2 {
            for j in 0..2 {
                let q = (0..2).map(|k| l[k * 2 + i] * l[k * 2 + j]).sum::<f64>();
                assert!((q - f64::from(i == j)).abs() < 1e-8);
                let a = (0..2).map(|k| l[2 * i + k] * r[2 * k + j]).sum::<f64>();
                let target = if op == Qr {
                    if i == j { 2. } else { 1. }
                } else {
                    2. * l[2 * i + j] + l[2 * (1 - i) + j]
                };
                assert!((a - target).abs() < 1e-8);
            }
        }
    }
    mixed!(
        Coordinates,
        vec![Op::Point {
            space: MM,
            xy: [1, 2]
        }],
        p(1., 2.)
    );
    test!(Rotate, vec![p(1., 0.), angle()], p(0., 1.));
    let to = |y| D::Vector(Space { frame: 4, ..MM }, vec![3., y]);
    test!(Reframe, vec![p(1., 0.), to(2.), angle()], to(3.));
    let tri = || D::Polygon(MM, vec![[0., 0.], [2., 0.], [0., 2.]]);
    test!(InPolygon, vec![tri(), p(1., 1.)], Value::Truth(True));
    test!(BoxOf, vec![tri()], D::Envelope([[0., 0.], [2., 2.]]));
    test!(
        SegmentHit,
        vec![p(0., 0.), p(1., 1.), p(0., 1.), p(1., 0.)],
        Value::Truth(True)
    );
    test!(
        LineDistance,
        vec![p(0., 3.), p(0., 0.), p(1., 0.)],
        D::Real(Unit::Mm, 3.)
    );
    test!(PlaneDistance, vec![x(), y(), x()], real(1.));
    let graph = |directed| D::Network {
        nodes: 3,
        directed,
        edges: vec![[0, 1, 2], [1, 2, 3], [0, 2, 8]],
    };
    let pair = || D::Pair([0, 2]);
    test!(
        Shortest,
        vec![graph(true), pair()],
        D::Route {
            nodes: vec![0, 1, 2],
            cost: 5
        }
    );

    let r: Request = serde_json::from_str(include_str!("../fixtures/a11/capacity.json")).unwrap();
    let out = plan(&r).unwrap().execute().unwrap();
    assert_eq!(
        out.values()[3],
        Value::Interval(Some(Bounds { lo: 5, hi: 5 }))
    );
    tested.insert(Cost.entry().id);
    test!(
        Flow,
        vec![graph(true), pair()],
        Value::Interval(Some(Bounds { lo: 10, hi: 10 }))
    );
    test!(Topo, vec![graph(true)], D::Order(vec![0, 1, 2]));
    test!(WeightedCycle, vec![graph(false)], Value::Truth(True));
    let net = || D::Network {
        nodes: 2,
        directed: false,
        edges: vec![[0, 1, 7]],
    };
    for op in [Matching, Spanning, Components] {
        tested.insert(op.entry().id);
        let o = data(op, vec![net()]).unwrap();
        match serde_json::from_value::<D>(o).unwrap() {
            D::Pairs(p) => {
                assert_eq!(p.len(), 1);
                assert_eq!(p[0][0] + p[0][1], 1)
            }
            D::Tree(t) => assert_eq!(t, vec![[0, 1, 7]]),
            D::Groups(mut g) => {
                assert_eq!(g.len(), 1);
                g[0].sort();
                assert_eq!(g[0], vec![0, 1])
            }
            _ => panic!(),
        }
    }
    mixed!(
        IntervalMul,
        vec![int(-2, 3), int(-4, 1)],
        Value::Interval(Some(Bounds { lo: -12, hi: 8 }))
    );
    mixed!(
        IntervalSub,
        vec![int(-2, 3), int(-4, 1)],
        Value::Interval(Some(Bounds { lo: -3, hi: 7 }))
    );
    let law = || D::Law(vec![[0., 0.25], [2., 0.75]]);
    test!(Expectation, vec![law()], real(1.5));
    test!(Variance, vec![law()], real(0.75));
    test!(Conditional, vec![D::Joint([0.25; 4])], real(0.5));
    let chance = |sources| D::Chance {
        p: 0.5,
        group: 1,
        sources,
    };
    test!(
        IndependentAnd,
        vec![chance(1), chance(2)],
        D::Chance {
            p: 0.25,
            sources: 3,
            group: 1
        }
    );
    test!(Probability, vec![chance(1)], real(0.5));
    test!(
        Bayes,
        vec![
            chance(1),
            D::Likelihood {
                yes: 0.8,
                no: 0.2,
                source: 2
            }
        ],
        D::Chance {
            p: 0.8,
            sources: 3,
            group: 0
        }
    );
    test!(RealAbove, vec![real(1.), real(0.)], Value::Truth(True));
    let samples = || v(&[1., 2., 3.]);
    let xy = || vec![samples(), v(&[3., 5., 7.])];
    test!(Mean, vec![samples()], real(2.));
    test!(SampleVariance, vec![samples()], real(1.));
    test!(Median, vec![v(&[3., 1., 2., 4.])], real(2.5));
    test!(Covariance, xy(), real(2.));
    test!(Correlation, xy(), real(1.));
    test!(
        Regression,
        xy(),
        D::Fit {
            intercept: 1.,
            slope: 2.
        }
    );
    let width = 4.30265272975 / 3f64.sqrt();
    test!(
        Mean95,
        vec![samples()],
        D::Estimate {
            mean: 2.,
            lo: 2. - width,
            hi: 2. + width
        }
    );
    test!(
        Before,
        vec![D::Span([1, 2]), D::Span([3, 4])],
        Value::Truth(True)
    );
    test!(
        Overlap,
        vec![D::Span([1, 2]), D::Span([2, 4])],
        Value::Truth(True)
    );
    let series = || D::Series(vec![[0, 1], [500, 1], [2000, 5]]);
    test!(
        Change,
        vec![series()],
        Value::Interval(Some(Bounds { lo: 4, hi: 4 }))
    );
    test!(RateOf, vec![series()], D::Rate(2.));
    test!(
        Transitions,
        vec![series()],
        Value::Interval(Some(Bounds { lo: 1, hi: 1 }))
    );
    for f in F::ALL {
        assert!(tested.contains(f.entry().id), "{f:?}");
    }
    assert_eq!(tested.len(), F::ALL.len());
}
#[test]
fn protected() {
    use Status::*;
    let error = |f, d| data(f, d).unwrap_err().status;
    assert_eq!(
        error(Inverse, vec![mat(&[1., 1., 1., 1. + 1e-14])]),
        Unstable
    );
    assert_eq!(
        error(Correlation, vec![v(&[1., 1.]), v(&[2., 3.])]),
        Unstable
    );
    assert_eq!(error(Mean, vec![v(&[0.; 4097])]), Exhausted);
    assert_eq!(error(Mean, vec![v(&[])]), Insufficient);
    assert_eq!(error(RootsReal, vec![poly(&[1, 0, 1])]), Impossible);
    assert_eq!(error(RootsReal, vec![poly(&[0, 0, 0, 1])]), Unsupported);
    assert_eq!(
        error(RatDiv, vec![D::Rational([1, 2]), D::Rational([0, 1])]),
        Invalid
    );
    assert_eq!(
        error(
            Det,
            vec![D::Matrix {
                rows: 2,
                cols: 2,
                values: vec![0.]
            }]
        ),
        Invalid
    );
    assert_eq!(error(Project, vec![v(&[2.]), v(&[0.])]), Unstable);
    assert_eq!(error(Mean, vec![p(1., 2.)]), Incompatible);
    assert_eq!(
        error(
            InPolygon,
            vec![
                D::Polygon(MM, vec![[0., 0.], [1., 1.], [2., 2.]]),
                p(0., 0.)
            ]
        ),
        Invalid
    );
    assert_eq!(
        error(Change, vec![D::Series(vec![[0, 5], [0, 6]])]),
        Invalid
    );
    assert_eq!(
        error(
            IndependentAnd,
            vec![
                D::Chance {
                    p: 0.5,
                    sources: 1,
                    group: 0
                },
                D::Chance {
                    p: 0.4,
                    sources: 2,
                    group: 0
                }
            ]
        ),
        Refused
    );
    assert_eq!(
        call(Singleton, vec![int(1, 2)]).unwrap_err().status,
        Insufficient
    );
    let missing = Op::Interval {
        unit: Count,
        bounds: None,
    };
    assert_eq!(
        call(IntervalMul, vec![missing, int(1, 3)]).unwrap(),
        serde_json::json!({"interval":null})
    );
    assert_eq!(
        call(IntervalMul, vec![int(i64::MAX, i64::MAX), int(2, 2)])
            .unwrap_err()
            .status,
        Failed
    );
}
#[test]
fn generated() {
    for i in -4..=4 {
        for j in -4..=4 {
            let a = i as f64;
            let b = j as f64;
            let r = data(Dot, vec![v(&[a, b]), v(&[a, -b])]).unwrap();
            assert_eq!(r["real"][1], a * a - b * b);
            let x = data(PolyMul, vec![poly(&[i, 1]), poly(&[j, 1])]).unwrap();
            assert_eq!(x, serde_json::json!(poly(&[i * j, i + j, 1])));
            let r = data(RootsReal, vec![poly(&[i * j, -i - j, 1])]).unwrap();
            let mut expected = vec![a.min(b), a.max(b)];
            expected.dedup();
            compare(&r, &serde_json::json!(D::Roots(expected)));
        }
    }
}

#[test]
fn cut_oracle_and_failures() {
    // Every labelled directed three-node network with absent/positive arcs.
    let arcs = [
        [0, 1, 3],
        [1, 0, 1],
        [1, 2, 4],
        [2, 1, 5],
        [0, 2, 2],
        [2, 0, 3],
    ];
    for mask in 0..64 {
        let edges: Vec<_> = arcs
            .iter()
            .enumerate()
            .filter(|(i, _)| mask & (1 << i) != 0)
            .map(|(_, e)| *e)
            .collect();
        let min_cut = [1u32, 3]
            .iter()
            .map(|set| {
                edges
                    .iter()
                    .filter(|[a, b, _]| set & (1 << a) != 0 && set & (1 << b) == 0)
                    .map(|e| e[2])
                    .sum::<u32>()
            })
            .min()
            .unwrap();
        let net = D::Network {
            nodes: 3,
            directed: true,
            edges,
        };
        let result = data(Flow, vec![net, D::Pair([0, 2])]).unwrap();
        assert_eq!(result["interval"]["lo"], min_cut);
    }
    let g = D::Network {
        nodes: 2,
        directed: true,
        edges: vec![[0, 1, 2], [1, 0, 1]],
    };
    assert_eq!(data(Topo, vec![g]).unwrap_err().status, Status::Impossible);
    assert_eq!(
        data(
            Shortest,
            vec![
                D::Network {
                    nodes: 2,
                    directed: false,
                    edges: vec![]
                },
                D::Pair([0, 1])
            ]
        )
        .unwrap_err()
        .status,
        Status::Impossible
    );
}
#[test]
fn additional_boundaries() {
    let q = |n| D::Rational([n, 1]);
    assert_eq!(
        data(RootsReal, vec![poly(&[4, 2])]).unwrap()["roots"][0],
        -2.
    );
    assert_eq!(
        data(ForAll, vec![D::Domain(vec![]), poly(&[5])]).unwrap()["truth"],
        "true"
    );
    assert_eq!(
        data(Minimize, vec![poly(&[1, -6, 1]), q(1), q(2)]).unwrap()["rational"][0],
        2
    );
    assert_eq!(
        data(RatAdd, vec![q(i64::MAX), q(1)]).unwrap_err().status,
        Status::Failed
    );
    assert_eq!(
        data(Conditional, vec![D::Joint([1., 0., 0., 0.])])
            .unwrap_err()
            .status,
        Status::Insufficient
    );
    assert!(
        data(
            Eigen,
            vec![D::Matrix {
                rows: 1,
                cols: 1,
                values: vec![1.]
            }]
        )
        .is_ok()
    );
    let v3 = Kind::Math(ami::a1::math::Type::Vector(SPACE, 3));
    let mut other = SPACE;
    other.frame += 1;
    let w3 = Kind::Math(ami::a1::math::Type::Vector(other, 3));
    assert!(!Dot.compatible(&[v3, w3]));
    assert!(Catalogue::full().candidates(&[v3, w3]).next().is_none());
    let reg = Catalogue::full();
    assert_eq!(reg.entries().len(), 98);
    let unique = reg.entries().iter().map(|e| e.id).collect::<HashSet<_>>();
    assert_eq!(unique.len(), reg.entries().len());
    assert!(reg.describe("unknown").is_none());
    assert!(reg.entries().iter().all(|e| reg.describe(e.id).is_some()));
    assert!(
        serde_json::from_str::<Op>(r#"{"op":"math","function":"unregistered","args":[]}"#).is_err()
    );
    let raw = include_str!("../fixtures/a11/clearance.json");
    assert!(serde_json::from_str::<Request>(&raw.replace("3,4", "3,4,NaN")).is_err());
}
#[test]
fn panel_and_negative_compositions() {
    let mut input: ami::a2::Input =
        serde_json::from_str(include_str!("../fixtures/a2/panel.json")).unwrap();
    for (value, truth) in [("25.0", Unknown), ("25.1", True), ("24.9", False)] {
        input.tokens[1].text = format!("B {value} C");
        let req = ami::a2::extended_panel(&input).unwrap();
        let p = plan(&req).unwrap();
        let out = p.execute().unwrap();
        assert_eq!(out.observation, input.expected.id);
        assert_eq!(out.answer(), Value::Truth(truth));
    }
    input.region.parent.clear();
    assert!(ami::a2::extended_panel(&input).is_err());
    for (raw, status) in [
        (
            include_str!("../fixtures/a11/bad-frame.json"),
            Status::Incompatible,
        ),
        (
            include_str!("../fixtures/a11/duplicate.json"),
            Status::Refused,
        ),
    ] {
        let r: Request = serde_json::from_str(raw).unwrap();
        assert_eq!(
            Catalogue::full()
                .plan(&r)
                .and_then(|p| p.execute())
                .unwrap_err()
                .status,
            status
        );
    }
}

#[test]
fn numerical_endpoints() {
    let rare = |sources| D::Chance {
        p: 1e-200,
        sources,
        group: 1,
    };
    assert_eq!(
        data(IndependentAnd, vec![rare(1), rare(2)])
            .unwrap_err()
            .status,
        Status::Unstable
    );
    assert_eq!(
        data(Conditional, vec![D::Joint([0., 1e-30, 0., 1.])])
            .unwrap_err()
            .status,
        Status::Unstable
    );
    assert_eq!(
        data(
            Bayes,
            vec![
                rare(1),
                D::Likelihood {
                    yes: 1e-200,
                    no: 1.,
                    source: 2
                }
            ]
        )
        .unwrap_err()
        .status,
        Status::Unstable
    );
    assert_eq!(data(Norm, vec![v(&[1e-200])]).unwrap()["real"][1], 1e-200);
    assert_eq!(
        data(Euclidean, vec![v(&[1e-200]), v(&[0.])]).unwrap()["real"][1],
        1e-200
    );
}
