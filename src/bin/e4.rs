//! Local serial E4 worker. Shares A1.1 probes and A2 protected evaluation.
#[path = "a11-bench/suite.rs"]
mod suite;
use ami::{
    a1::{Request, Truth, Value, math::Registry},
    a2::{self, Input, Route, Task, Template},
};
use serde_json::{Value as Json, json};
use std::{
    hint::black_box,
    io::{self, Write},
};

fn batch(stage: &str, n: usize) -> Json {
    let name = stage.trim_end_matches("_cached");
    let source = match name {
        "capacity" => include_str!("../../fixtures/a11/capacity.json"),
        "constraints" => include_str!("../../fixtures/a11/constraints.json"),
        "integral" => include_str!("../../fixtures/a11/integral.json"),
        _ => panic!("invalid batch"),
    };
    let r: Request = serde_json::from_str(source).unwrap();
    let reg = Registry::full();
    let plan = reg.plan(&r).unwrap();
    for _ in 0..n {
        let fresh;
        let p = if stage == name {
            fresh = reg.plan(black_box(&r)).unwrap();
            &fresh
        } else {
            black_box(&plan)
        };
        let out = p.execute().unwrap();
        assert_eq!(out.observation, r.observation);
        if name == "integral" {
            let Value::Object(i) = out.answer() else {
                panic!("missing integral")
            };
            assert_eq!(json!(out.objects[i]), json!({"rational":[1,3]}));
        } else {
            assert_eq!(out.answer(), Value::Truth(Truth::True));
        }
        black_box(out);
    }
    json!(n)
}
fn main() {
    assert!(!black_box(cfg!(debug_assertions)));
    if std::env::args().nth(1).as_deref() == Some("coverage") {
        println!("{}", suite::coverage());
        return;
    }
    for line in io::stdin().lines().map_while(Result::ok) {
        let (mode, data): (String, Json) = serde_json::from_str(&line).unwrap();
        let result = if mode == "probe" {
            let (level, width, op, n): (usize, usize, String, usize) =
                serde_json::from_value(data).unwrap();
            assert!((1..=4_000_000).contains(&n) && width <= 4096 && level <= 98);
            match op.trim_end_matches("_cached") {
                "capacity" | "integral" | "constraints" => batch(&op, n),
                _ => suite::workload(level, width, &op, n, || {}, || [0; 2]),
            }
        } else {
            let input: Input = serde_json::from_value(data).unwrap();
            let route: Route = serde_json::from_value(json!(mode)).unwrap();
            let task = Task::Joint;
            let t = (route == Route::Reuse).then(|| Template::new(&input, task).unwrap());
            json!(a2::run(&input, task, route, t.as_ref()))
        };
        println!("{result}");
        io::stdout().flush().unwrap();
    }
}
