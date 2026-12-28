use ami::{
    a1::{Space, Truth::*, Unit},
    foundations::{Program, R, Step, Value, Value::*, combine},
};
fn call(op: &str, v: Vec<Value>) -> R<Value> {
    let args = (0..v.len()).collect();
    let p = Program {
        schema: "ami.math.v1".into(),
        observation: "check".into(),
        inputs: v,
        steps: vec![Step {
            op: op.into(),
            args,
        }],
    };
    let mut out = p.plan()?.execute()?;
    Ok(out.pop().unwrap())
}
#[test]
fn operator_laws() {
    for (and, or) in [
        ("minimum", "maximum"),
        ("product", "sum_or"),
        ("luk_and", "luk_or"),
    ] {
        for name in [and, or] {
            let f = |x, y| combine(name, x, y).unwrap();
            for i in 0..=20 {
                let x = i as f64 / 20.;
                assert!((f(x, if name == and { 1. } else { 0. }) - x).abs() < 1e-14);
                for j in 0..=20 {
                    let y = j as f64 / 20.;
                    assert_eq!(f(x, y), f(y, x));
                    assert!((0.0..=1.).contains(&f(x, y)));
                    assert!(f(x, y) <= f(x, (y + 0.05).min(1.)) + 1e-14);
                    assert!(
                        (combine(and, x, y).unwrap() + combine(or, 1. - x, 1. - y).unwrap() - 1.)
                            .abs()
                            < 1e-14
                    );
                    for k in 0..=20 {
                        let z = k as f64 / 20.;
                        assert!((f(f(x, y), z) - f(x, f(y, z))).abs() < 1e-14);
                    }
                }
            }
        }
    }
    assert!(combine("product", f64::NAN, 0.).is_err());
    assert_eq!(combine("residuum", 1., 0.), Ok(0.));
}
#[test]
fn bounded_sets() {
    for x in 0..16u64 {
        for y in 0..16u64 {
            for (name, bits) in [
                ("union", x | y),
                ("intersection", x & y),
                ("difference", x & !y),
                ("symmetric_difference", x ^ y),
            ] {
                assert_eq!(
                    call(name, vec![Set((1, x)), Set((1, y))]),
                    Ok(Set((1, bits)))
                );
            }
            assert_eq!(
                call("subset", vec![Set((1, x)), Set((1, y))]),
                Ok(Truth((x & y == x).into()))
            );
        }
    }
    assert_eq!(
        call("member", vec![Atom((1, 63)), Set((1, 1 << 63))]),
        Ok(Truth(True))
    );
    assert_eq!(
        call("cartesian", vec![Set((1, u64::MAX)); 2]),
        Err("exhausted")
    );
    assert_eq!(
        call("union", vec![Set((1, 1)), Set((2, 1))]),
        Err("incompatible")
    );
}
#[test]
fn reachability_and_correspondence() {
    let r = |v| Relation((1, 1, v));
    let a = r(vec![[0, 1], [1, 2]]);
    let c = r(vec![[0, 1], [0, 2], [1, 2]]);
    assert_eq!(call("closure", vec![a.clone()]), Ok(c.clone()));
    assert_eq!(call("closure", vec![c.clone()]), Ok(c.clone()));
    assert_eq!(
        call("subrelation", vec![a.clone(), c.clone()]),
        Ok(Truth(True))
    );
    assert_eq!(call("domain", vec![a.clone()]), Ok(Set((1, 3))));
    assert_eq!(
        call("compose_relation", vec![a.clone(); 2]),
        Ok(r(vec![[0, 2]]))
    );
    let inv = call("inverse_relation", vec![a.clone()]).unwrap();
    assert_eq!(call("inverse_relation", vec![inv]), Ok(a.clone()));
    let id = r(vec![[0, 0], [1, 1], [2, 2]]);
    for name in ["partial_order", "equivalence"] {
        assert_eq!(call(name, vec![id.clone()]), Ok(Truth(True)))
    }
    assert_eq!(call("total_order", vec![id.clone()]), Ok(Truth(False)));
    assert_eq!(
        call("preserves", vec![a.clone(), c.clone(), id]),
        Ok(Truth(True))
    );
    assert_eq!(
        call("preserves", vec![c, a, r(vec![])]),
        Err("insufficient")
    );
}
#[test]
fn sufficient_information() {
    assert_eq!(call("any", vec![Evidence(vec![])]), Ok(Truth(False)));
    assert_eq!(call("all", vec![Evidence(vec![])]), Ok(Truth(True)));
    let v = Evidence(vec![True, Unknown]);
    assert_eq!(
        call("exactly", vec![v.clone(), Count(1)]),
        Ok(Truth(Unknown))
    );
    assert_eq!(call("at_least", vec![v, Count(1)]), Ok(Truth(True)));
    assert_eq!(
        call("resolve", vec![Truth(True), Truth(False)]),
        Err("contradiction")
    );
    for (op, want) in [
        ("both", False),
        ("either", Unknown),
        ("entails", True),
        ("xor", Unknown),
    ] {
        assert_eq!(
            call(op, vec![Truth(False), Truth(Unknown)]),
            Ok(Truth(want))
        );
    }
    assert_eq!(
        call("eligible", vec![Truth(False), Grade(Some(1.))]),
        Err("refused")
    );
    assert_eq!(
        call("cut", vec![Grade(None), Grade(Some(0.))]),
        Ok(Truth(Unknown))
    );
    assert_eq!(
        call("minimum", vec![Grade(Some(0.)), Grade(None)]),
        Ok(Grade(None))
    );
    for bad in [
        Probability(0.8),
        Utility(0.8),
        Preference(0.8),
        Confidence(0.8),
        Truth(True),
    ] {
        assert_eq!(
            call("minimum", vec![bad, Grade(Some(1.))]),
            Err("incompatible")
        )
    }
}
#[test]
fn anchors_and_shapes() {
    let s = Space {
        unit: Unit::Mm,
        frame: 1,
    };
    let a = |v| Anchors((1, v));
    assert_eq!(call("cosine", vec![a(vec![0.]); 2]), Err("undefined"));
    assert_eq!(
        call("cosine", vec![a(vec![1.]), a(vec![1., 2.])]),
        Err("incompatible")
    );
    assert_eq!(
        call("cosine", vec![a(vec![1e300, 0.]), a(vec![0., 1e-300])]),
        Ok(Similarity(0.))
    );
    let triangle = Polygon((s, vec![[0., 0.], [3., 0.], [0., 4.]]));
    assert_eq!(call("area", vec![triangle.clone()]), Ok(Area((s, 6.))));
    assert_eq!(call("perimeter", vec![triangle]), Ok(Reading((s, 12.))));
    assert!(call("area", vec![Polygon((s, vec![[0., 0.]; 3]))]).is_err());
    assert_eq!(
        call("entropy", vec![Distribution(vec![0., 0.5, 0.5])]),
        Ok(Bits(1.))
    );
    assert_eq!(
        call("weighted", vec![Samples((s, vec![[1., 1.], [3., 3.]]))]),
        Ok(Reading((s, 2.5)))
    );
    assert_eq!(call("fraction", vec![Count(1), Count(0)]), Err("undefined"));
}
#[test]
fn graded_curves() {
    let s = Space {
        unit: Unit::Pixel,
        frame: 2,
    };
    use ami::foundations::Curve as C;
    for (curve, y) in [
        (C::Triangle([-1., 0., 1.]), 1.),
        (C::Trapezoid([-2., -1., 1., 2.]), 1.),
        (C::Gaussian([0., 1.]), 1.),
        (C::Sigmoid([0., 1.]), 0.5),
        (C::Linear(vec![[-1., 1.], [1., 0.]]), 0.5),
    ] {
        assert_eq!(
            call(
                "membership",
                vec![Reading((s, 0.)), Value::Curve((s, curve))]
            ),
            Ok(Grade(Some(y)))
        );
    }
    assert_eq!(
        call("hedge", vec![Grade(Some(0.5)), Exponent(2.)]),
        Ok(Grade(Some(0.25)))
    );
    assert_eq!(
        call(
            "max_min",
            vec![
                Grades(vec![Some(0.4), Some(0.6)]),
                Grades(vec![Some(1.), Some(0.5)])
            ]
        ),
        Ok(Grade(Some(0.5)))
    );
}
