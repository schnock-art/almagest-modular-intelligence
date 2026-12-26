//! Warm reasoning benchmark. Request and report traffic are outside worker wall.
use ami::a1::Truth;
use ami::a2::{self, Input, Route, Task, Template};
use serde_json::json;
use std::{
    hint::black_box as opaque,
    io::{self, Write},
    time::Instant,
};

fn batch(xs: &[Input], task: Task, mode: &str, n: usize) -> serde_json::Value {
    let t = Template::new(&xs[0], task).unwrap();
    let refs: Vec<_> = xs
        .iter()
        .map(|x| {
            let binding = t.bind(x).unwrap();
            binding.verify_immutable().unwrap();
            let out = binding.execute().unwrap();
            assert_eq!(out, a2::run(x, task, Route::Fixed, None).unwrap());
            out
        })
        .collect();
    let first = &xs[0];
    let encoded = serde_json::to_vec(first).unwrap();
    let bound = t.bind(first).unwrap();
    let route = match mode {
        "fixed" => Some(Route::Fixed),
        "fresh" => Some(Route::Fresh),
        "reuse" => Some(Route::Reuse),
        "text" => Some(Route::Text),
        _ => None,
    };
    let mut changed = first.clone();
    changed.expected.context.device = Some("next-device".into());
    changed.observation.device = changed.expected.context.device.clone();
    let start = Instant::now();
    let mut unknown = 0;
    if let Some(route) = route {
        let cache = if route == Route::Reuse {
            Some(Template::new(opaque(first), task).unwrap())
        } else {
            None
        };
        for i in 0..n {
            let j = i % xs.len();
            let d = a2::run(opaque(&xs[j]), task, route, cache.as_ref()).unwrap();
            assert_eq!(d, refs[j]);
            unknown += usize::from(d.answer == Truth::Unknown);
            opaque(d);
        }
    } else {
        for _ in 0..n {
            match mode {
                "compile" => {
                    opaque(Template::new(opaque(first), task).unwrap());
                }
                "adapt" => {
                    opaque(a2::adapt(opaque(first), task).unwrap());
                }
                "bind" => {
                    opaque(t.bind(opaque(first)).unwrap());
                }
                "execute" => {
                    opaque(opaque(&bound).execute().unwrap());
                }
                "rebuild" => {
                    assert!(t.bind(opaque(&changed)).is_err());
                    let replacement = Template::new(opaque(&changed), task).unwrap();
                    opaque(replacement.bind(opaque(&changed)).unwrap());
                }
                "encode" => {
                    opaque(serde_json::to_vec(opaque(first)).unwrap());
                }
                "parse" => {
                    opaque(serde_json::from_slice::<Input>(opaque(&encoded)).unwrap());
                }
                "present" => {
                    opaque(serde_json::to_vec(opaque(&refs[0])).unwrap());
                }
                _ => panic!("unknown diagnostic"),
            }
        }
    }
    let wall = start.elapsed().as_nanos();
    json!([
        wall,
        unknown,
        encoded.len(),
        size_of::<Template>(),
        size_of_val(&bound)
    ])
}
fn main() {
    assert!(!opaque(cfg!(debug_assertions)));
    let xs: Vec<Input> =
        serde_json::from_slice(&std::fs::read(std::env::args().nth(1).unwrap()).unwrap()).unwrap();
    let mut lines = io::stdin().lines();
    while let Some(line) = lines.next() {
        let (task, mode, stream, n): (Task, String, bool, usize) =
            serde_json::from_str(&line.unwrap()).unwrap();
        let inputs = if stream { &xs[..] } else { &xs[..1] };
        batch(inputs, task, &mode, 256);
        println!("ready");
        io::stdout().flush().unwrap();
        assert_eq!(lines.next().unwrap().unwrap(), "go");
        println!("{}", batch(inputs, task, &mode, n));
        io::stdout().flush().unwrap();
    }
}
