use ami::{
    a1,
    foundations::{Kind, PORTS, Program, candidates, combine},
};
use serde_json::{Value, json};
use std::{collections::HashMap, hint::black_box as bb, time::Instant};
fn test(stage: &str, n: usize, begin: fn(), end: fn() -> [usize; 2]) -> Value {
    let old = a1::math::Registry::full();
    let request: a1::Request =
        serde_json::from_str(include_str!("../../../fixtures/a1/instrument.json")).unwrap();
    let base = old.plan(&request).unwrap();
    let p: Program = serde_json::from_str(include_str!("../../../fixtures/a12/near.json")).unwrap();
    let plan = p.plan().unwrap();
    let len = if stage.ends_with("98") { 98 } else { 150 };
    let rich: Vec<_> = old
        .entries()
        .iter()
        .map(|e| (e.id, e.family, e.ports, e.meaning, e.work))
        .chain(
            PORTS
                .iter()
                .map(|e| (e.id, e.family, e.property, "typed", "bounded")),
        )
        .take(len)
        .collect();
    let thin: Vec<_> = rich.iter().map(|e| e.0).collect();
    let mut index = HashMap::new();
    for e in PORTS {
        index.entry(e.inputs).or_insert_with(Vec::new).push(e);
    }
    let keys: &[&[Kind]] = &[
        &[Kind::Set; 2],
        &[Kind::Grade; 2],
        &[Kind::Relation],
        &[Kind::Truth; 2],
    ];
    assert_eq!(rich.len(), len);
    assert_eq!(
        base.execute().unwrap().answer(),
        a1::Value::Truth(a1::Truth::Unknown)
    );
    assert!(
        matches!(plan.execute().unwrap().last(),Some(ami::foundations::Value::Grade(Some(x))) if (*x-0.56).abs()<1e-12)
    );
    let run = |times: usize| {
        macro_rules! repeat {
            ($e:expr) => {
                for _ in 0..times {
                    bb($e);
                }
            };
        }
        match stage {
            "rich98" | "rich150" => repeat!(bb(&rich).iter().map(|e| e.0.len()).sum::<usize>()),
            "thin98" | "thin150" => repeat!(bb(&thin).iter().map(|e| e.len()).sum::<usize>()),
            "legacy98" | "legacy150" => repeat!(bb(&base).execute().unwrap()),
            "plan" => repeat!(bb(&p).plan().unwrap()),
            "fresh" => repeat!(bb(&p).plan().unwrap().execute().unwrap()),
            "cached" => repeat!(bb(&plan).execute().unwrap()),
            "direct" => repeat!(((1. - bb(3.0_f64) / 10.) * bb(0.8), bb(true))),
            "scan" => repeat!(
                keys.iter()
                    .map(|k| candidates(bb(k), "").count())
                    .sum::<usize>()
            ),
            "index" => repeat!(
                keys.iter()
                    .map(|k| index.get(*bb(k)).unwrap().len())
                    .sum::<usize>()
            ),
            "property" => repeat!(
                keys.iter()
                    .enumerate()
                    .map(|(i, k)| candidates(
                        bb(k),
                        if i == 2 { "involution" } else { "commutative" }
                    )
                    .count())
                    .sum::<usize>()
            ),
            "fuzzy" => repeat!((
                combine("product", bb(0.31), bb(0.74)).unwrap(),
                combine("sum_or", bb(0.31), bb(0.74)).unwrap()
            )),
            "plain" => repeat!({
                let (a, b) = (bb(0.31_f64), bb(0.74));
                (a * b, a + b - a * b)
            }),
            "mean" => repeat!((bb(0.31) + bb(0.74)) / 2.),
            "crisp" => repeat!(bb(0.31) >= 0.5 && bb(0.74) >= 0.5),
            _ => panic!("unregistered stage"),
        }
    };
    run(256);
    begin();
    let t = Instant::now();
    run(n);
    let ns = t.elapsed().as_nanos();
    let alloc = end();
    bb(&rich);
    json!([
        ns,
        alloc,
        rich.capacity() * std::mem::size_of_val(&rich[0]),
        thin.capacity() * std::mem::size_of::<&str>()
    ])
}
pub fn worker(begin: fn(), end: fn() -> [usize; 2]) {
    for line in std::io::stdin().lines() {
        let line = line.unwrap();
        if line.starts_with('{') {
            let p: Program = serde_json::from_str(&line).unwrap();
            let result = p.plan().and_then(|q| q.execute());
            println!("{}", serde_json::to_string(&result).unwrap());
            continue;
        }
        let (s, n): (String, usize) = serde_json::from_str(&line).unwrap();
        assert!(n <= 10_000_000);
        println!("{}", test(&s, n, begin, end));
    }
}
