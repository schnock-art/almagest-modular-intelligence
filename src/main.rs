use ami::{Error, FRAME, Inputs, Observation, Registry, Request, SOLVER};
use serde_json::{Value, json};
use std::{env, fs, hint::black_box, process, time::Instant};

fn fail(code: &str, message: String) -> Error {
    Error {
        code: code.into(),
        port: None,
        message,
    }
}
fn example(i: usize) -> Request {
    let make = |unit: &str, value| Observation {
        kind: "longitude.v1".into(),
        unit: unit.into(),
        frame: FRAME.into(),
        time: "benchmark".into(),
        value,
    };
    Request {
        schema: "ami.request.v1".into(),
        target: SOLVER.into(),
        inputs: Inputs {
            a: make("deg", (((i % 36000) * 37 % 36000) as f64) / 100.0),
            b: make("turn", (((i % 10000) * 73 % 10000) as f64) / 10000.0),
        },
    }
}
fn bench(n: usize) -> Result<Value, Error> {
    if n == 0 {
        return Err(fail(
            "invalid_iterations",
            "Expected a positive iteration count, received 0.".into(),
        ));
    }
    let registry = Registry::default();
    let p = ami::plan(&example(0), &registry)?;
    let run = |path: usize, count: usize| -> Result<f64, Error> {
        let mut sum = 0.0;
        for i in 0..count {
            let r = black_box(example(i));
            let value = match path {
                0 => {
                    let d = (r.inputs.a.value - r.inputs.b.value * 360.0).abs();
                    d.min(360.0 - d)
                }
                1 => ami::execute(&r, &p, &registry)?.value,
                _ => ami::run(&r, &registry)?.result.value,
            };
            sum += black_box(value);
        }
        Ok(black_box(sum))
    };
    for path in 0..3 {
        run(path, n.min(1000))?;
    }
    let mut times = [Vec::new(), Vec::new(), Vec::new()];
    let mut checks = [0.0; 3];
    for batch in 0..5 {
        for j in 0..3 {
            let path = (j + batch) % 3;
            let start = Instant::now();
            let sum = run(path, n)?;
            times[path].push(start.elapsed().as_secs_f64() * 1e9 / n as f64);
            checks[path] = sum;
        }
    }
    if (checks[0] - checks[1]).abs() > 1e-8 || (checks[0] - checks[2]).abs() > 1e-8 {
        return Err(fail(
            "benchmark_mismatch",
            format!("Expected equal checksums, received {checks:?}."),
        ));
    }
    let names = ["inline", "reused_plan", "planning_and_execution"];
    let paths: Vec<_> = (0..3).map(|i| { let mut sorted = times[i].clone(); sorted.sort_by(f64::total_cmp); json!({"path":names[i], "median_ns_per_pair":sorted[2], "range_ns_per_pair":[sorted[0],sorted[4]], "batch_ns_per_pair":times[i], "checksum":checks[i]}) }).collect();
    Ok(
        json!({"iterations_per_batch": n, "batches":5, "sequence":"a=(i*37 mod 36000)/100 degrees; b=(i*73 mod 10000)/10000 turns", "includes":"request construction and kernel; excludes JSON, file access and process startup", "paths":paths, "energy_joules":null, "energy_reason":"No energy meter available."}),
    )
}
fn command() -> Result<Value, Error> {
    let args: Vec<String> = env::args().skip(1).collect();
    let registry = Registry::default();
    match args.as_slice() {
        [cmd] if cmd == "list" => Ok(
            json!({"modules":[{"id":SOLVER,"inputs":{"a":{"kind":"longitude.v1","unit":"deg","frame":FRAME},"b":{"kind":"longitude.v1","unit":"deg","frame":FRAME}},"output":{"kind":"angular_distance.v1","unit":"deg"},"cross_input":"nonempty identical time"},{"id":"turn_to_deg.v1","input":{"kind":"longitude.v1","unit":"turn","frame":FRAME},"output":{"kind":"longitude.v1","unit":"deg","frame":FRAME},"preserves":["kind","frame","time"]}]}),
        ),
        [cmd, path] if cmd == "plan" || cmd == "run" => {
            let s = fs::read_to_string(path).map_err(|e| {
                fail(
                    "file_error",
                    format!("Expected a readable request file; received {e}."),
                )
            })?;
            let r = ami::parse_request(&s)?;
            if cmd == "plan" {
                Ok(json!(ami::plan(&r, &registry)?))
            } else {
                Ok(json!(ami::run(&r, &registry)?))
            }
        }
        [cmd, flag, count] if cmd == "bench" && flag == "--iterations" => {
            let n = count.parse().map_err(|_| {
                fail(
                    "invalid_iterations",
                    format!("Expected a positive integer, received {count}."),
                )
            })?;
            bench(n)
        }
        _ => Err(fail(
            "usage",
            "Expected list, plan FILE, run FILE, or bench --iterations N.".into(),
        )),
    }
}
fn main() {
    match command() {
        Ok(v) => println!("{v}"),
        Err(e) => {
            eprintln!("{}", serde_json::to_string(&e).expect("serializable error"));
            process::exit(1);
        }
    }
}
