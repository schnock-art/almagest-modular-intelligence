use ami::a1::{
    self, Kind, Op, Request, Space, Truth, Unit, Value,
    math::{Data, Function, Registry, Type},
};
use ami::a2::{self, Task, Template};
use nalgebra::DVectorView;
use serde_json::{Value as Json, json};
use std::{hint::black_box as opaque, time::Instant};

const SPACE: Space = Space {
    frame: 1,
    unit: Unit::Count,
};
fn vectors(x: &[f64], y: &[f64]) -> Request {
    Request {
        schema: "ami.a11.v1".into(),
        domain: "typed.v1".into(),
        observation: "vector".into(),
        steps: vec![
            Op::Input {
                data: Data::Vector(SPACE, x.to_vec()),
            },
            Op::Input {
                data: Data::Vector(SPACE, y.to_vec()),
            },
            Op::Math {
                function: Function::Dot,
                args: vec![0, 1],
            },
            Op::Input {
                data: Data::Real(Unit::Count, 0.),
            },
            Op::Math {
                function: Function::RealAbove,
                args: vec![2, 3],
            },
        ],
    }
}
fn dot(x: &[f64], y: &[f64]) -> f64 {
    DVectorView::from_slice(x, x.len()).dot(&DVectorView::from_slice(y, y.len()))
}
fn checked(r: &Request) -> Truth {
    let input = |i| match &r.steps[i] {
        Op::Input { data } => data,
        _ => unreachable!(),
    };
    let (a, b, c) = (input(0), input(1), input(3));
    assert_eq!(a.port().unwrap(), b.port().unwrap());
    assert_eq!(c.port().unwrap(), Type::Real(Unit::Count));
    let (Data::Vector(space, x), Data::Vector(_, y), Data::Real(_, threshold)) = (a, b, c) else {
        unreachable!()
    };
    assert_eq!(space.unit, Unit::Count);
    let v = dot(x, y);
    assert!(v.abs() <= 1e100);
    opaque((&r.observation, v));
    Truth::from(v > *threshold)
}
pub fn workload(
    level: usize,
    width: usize,
    stage: &str,
    n: usize,
    begin: impl FnOnce(),
    end: impl FnOnce() -> [usize; 2],
) -> Json {
    let reg = Registry::prefix(level);
    let mut old: a2::Input =
        serde_json::from_str(include_str!("../../../fixtures/a2/panel.json")).unwrap();
    let first = old.clone();
    let id = "a2/1/101/00000000000000000000000000000001".to_string();
    old.expected.id = id.clone();
    old.expected.sequence = 101;
    old.expected.timestamp_ns = Some(10100000000);
    old.observation.id = id.clone();
    old.observation.sequence = 101;
    old.observation.timestamp_ns = old.expected.timestamp_ns;
    old.region.parent = id.clone();
    old.region.id = format!("{id}/crop/16/0/800/400");
    for t in &mut old.tokens {
        t.source = old.region.id.clone();
    }
    old.tokens[1].text = "B 19.0 C".into();
    let frames = [first, old];
    let template =
        || Template::registered(opaque(&frames[0]), Task::Joint, Some(opaque(&reg))).unwrap();
    let bound = template();
    for (i, input) in frames.iter().enumerate() {
        let b = bound.bind(input).unwrap();
        b.verify_immutable().unwrap();
        assert_eq!(b.execute().unwrap().answer, Truth::from(i == 0));
    }
    let valid: Request =
        serde_json::from_str(include_str!("../../../fixtures/a1/instrument.json")).unwrap();
    let bad: Request =
        serde_json::from_str(include_str!("../../../fixtures/a1/incompatible.json")).unwrap();
    let base = reg.plan(&valid).unwrap();
    let kinds = [Kind::Math(Type::Vector(SPACE, 3)); 2];
    let candidates = reg.candidates(&kinds).count();
    let (x, y) = (vec![1.; width], vec![2.; width]);
    let req = vectors(&x, &y);
    let cached = if width > 0 {
        Some(reg.plan(&req).unwrap())
    } else {
        None
    };
    let mut buffer = Vec::new();
    let lookups = ["above", "distance", "nonexistent"];
    begin();
    let start = Instant::now();
    macro_rules! repeat {
        ($expr:expr) => {
            for _ in 0..n {
                opaque($expr);
            }
        };
    }
    match stage {
        "build" => repeat!(Registry::prefix(opaque(level))),
        "lookup" => {
            for j in 0..n {
                let name = opaque(lookups[j % 3]);
                assert_eq!(reg.find(name).map(|e| e.id), (j % 3 != 2).then_some(name));
            }
        }
        "candidates" => repeat!(assert_eq!(
            reg.candidates(opaque(&kinds)).count(),
            candidates
        )),
        "check" => {
            for j in 0..n {
                let r = if j % 2 == 0 { &valid } else { &bad };
                assert_eq!(a1::plan(opaque(r)).is_ok(), j % 2 == 0);
            }
        }
        "plan" => repeat!(reg.plan(opaque(&valid)).unwrap()),
        "execute" => repeat!({
            let r = opaque(&base).execute().unwrap();
            assert_eq!(r.answer(), Value::Truth(Truth::Unknown));
            opaque(r.values());
        }),
        "template" => repeat!(template()),
        "rebind" => {
            for j in 0..n {
                let input = opaque(&frames[j % 2]);
                let result = bound.bind(input).unwrap().execute().unwrap();
                assert_eq!(result.source, input.observation.id);
                assert_eq!(result.answer, Truth::from(j % 2 == 0));
                opaque(result);
            }
        }
        "kernel" => repeat!(assert_eq!(dot(opaque(&x), opaque(&y)), 2. * width as f64)),
        "hand" => repeat!(assert_eq!(checked(opaque(&req)), Truth::True)),
        "convert" => repeat!(vectors(opaque(&x), opaque(&y))),
        "validate" => repeat!(a1::plan(opaque(&req)).unwrap()),
        "fresh" | "reuse" => {
            for _ in 0..n {
                let new;
                let plan = if stage == "fresh" {
                    new = reg.plan(opaque(&req)).unwrap();
                    &new
                } else {
                    opaque(cached.as_ref().unwrap())
                };
                let out = if stage == "fresh" {
                    plan.execute()
                } else {
                    plan.execute_reusing(std::mem::take(&mut buffer))
                }
                .unwrap();
                assert_eq!(out.answer(), Value::Truth(Truth::True));
                assert_eq!(out.observation, req.observation);
                opaque(&out.objects);
                buffer = out.objects;
            }
        }
        _ => panic!("unregistered stage"),
    };
    drop(buffer);
    let elapsed = start.elapsed().as_nanos();
    let allocations = end();
    json!([elapsed, reg.reserved_bytes(), candidates, allocations])
}
pub fn coverage() -> Json {
    let panel: a2::Input =
        serde_json::from_str(include_str!("../../../fixtures/a2/panel.json")).unwrap();
    let tasks = [
        "instrument",
        "constraints",
        "fit",
        "clearance",
        "capacity",
        "risk",
        "integral",
        "anomaly",
        "panel",
        "bad-frame",
        "duplicate",
    ];
    let mut rows = vec![];
    for size in [22, 40, 60, Registry::full().entries().len()] {
        let reg = Registry::prefix(size);
        let mut outcomes = vec![];
        for task in tasks {
            let req = match task {
                "instrument" => {
                    serde_json::from_str(include_str!("../../../fixtures/a1/instrument.json"))
                        .unwrap()
                }
                "panel" => a2::extended_panel(&panel).unwrap(),
                _ => serde_json::from_slice(
                    &std::fs::read(format!("fixtures/a11/{task}.json")).unwrap(),
                )
                .unwrap(),
            };
            let result = reg
                .plan(&req)
                .and_then(|p| p.execute())
                .map(|r| match r.answer() {
                    Value::Object(i) => json!(r.objects[i]),
                    other => json!(other),
                });
            outcomes.push(json!([task, result]));
        }
        let typed = reg
            .candidates(&[Kind::Math(Type::Vector(SPACE, 3)); 2])
            .map(|x| x.id)
            .collect::<Vec<_>>();
        rows.push(json!([size, outcomes, typed]));
    }
    json!(rows)
}
