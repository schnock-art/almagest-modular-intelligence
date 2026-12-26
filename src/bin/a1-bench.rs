//! A1 release-only specialised comparison. No telemetry inside a task.
use ami::a1::*;
use serde_json::json;
use std::{
    hint::black_box as opaque,
    io::{self, Write},
    time::Instant,
};

fn make(case: usize, depth: usize) -> Request {
    let mut r: Request =
        serde_json::from_str(include_str!("../../fixtures/a1/instrument.json")).unwrap();
    r.observation = format!("panel-{case}");
    if case == 0 {
        r.steps[0] = Op::Point {
            space: Space {
                frame: 1,
                unit: Unit::Pixel,
            },
            xy: [8, 4],
        };
    }
    if case == 2 {
        r.steps[3] = Op::Interval {
            unit: Unit::MilliC,
            bounds: Some(Bounds {
                lo: 27000,
                hi: 28000,
            }),
        };
    }
    for _ in 0..depth {
        r.steps.push(Op::Not {
            a: r.steps.len() - 1,
        });
    }
    r
}
// The generator fixes wiring. The same planner validates the borrowed request.
fn direct(p: &Plan<'_>) -> [Value; LIMIT] {
    let s = &p.request().steps;
    let Op::Point { xy, .. } = s[0] else {
        unreachable!()
    };
    let Op::Region { lo, hi, .. } = s[1] else {
        unreachable!()
    };
    let Op::Interval {
        bounds: Some(x), ..
    } = s[3]
    else {
        unreachable!()
    };
    let Op::Interval {
        bounds: Some(y), ..
    } = s[4]
    else {
        unreachable!()
    };
    let inside = lo[0] <= xy[0] && xy[0] <= hi[0] && lo[1] <= xy[1] && xy[1] <= hi[1];
    let above = if x.lo > y.hi {
        Truth::True
    } else if x.hi <= y.lo {
        Truth::False
    } else {
        Truth::Unknown
    };
    let mut answer = if inside { above } else { Truth::False };
    let mut out = [Value::Truth(Truth::Unknown); LIMIT];
    out[0] = Value::Point(xy);
    out[1] = Value::Region(lo, hi);
    out[2] = Value::Truth(inside.into());
    out[3] = Value::Interval(Some(x));
    out[4] = Value::Interval(Some(y));
    out[5] = Value::Truth(above);
    out[6] = Value::Truth(answer);
    for item in &mut out[7..s.len()] {
        answer = answer.negate();
        *item = Value::Truth(answer);
    }
    out
}
fn batch(mode: &str, depth: usize, n: usize, inputs: &[Request], plans: &[Plan<'_>]) -> u128 {
    let start = Instant::now();
    for j in 0..n {
        let i = j % 3;
        let fresh;
        let p = match mode {
            "plan" | "fresh" | "direct_fresh" => {
                fresh = plan(opaque(&inputs[i])).unwrap();
                opaque(&fresh)
            }
            "direct" | "reuse" => opaque(&plans[i]),
            _ => panic!("bad mode"),
        };
        assert!(std::ptr::eq(p.request(), &inputs[i]));
        if mode == "plan" {
            opaque(p.kinds());
            continue;
        }
        let specialised;
        let receipt;
        let trace = if matches!(mode, "direct" | "direct_fresh") {
            specialised = direct(p);
            &specialised[..7 + depth]
        } else {
            receipt = p.execute().unwrap();
            assert!(std::ptr::eq(receipt.request, p.request()));
            receipt.values()
        };
        let expected = [Truth::False, Truth::Unknown, Truth::True][i];
        assert_eq!(opaque(trace)[6 + depth], Value::Truth(expected));
        opaque(&p.request().observation);
    }
    start.elapsed().as_nanos()
}
fn main() {
    assert!(!opaque(cfg!(debug_assertions)));
    let mut lines = io::stdin().lines();
    while let Some(line) = lines.next() {
        let (mode, depth, n): (String, usize, usize) =
            serde_json::from_str(&line.unwrap()).unwrap();
        assert!(matches!(depth, 0 | 4 | 16) && n > 0);
        let inputs: Vec<_> = (0..3).map(|i| make(i, depth)).collect();
        let plans: Vec<_> = inputs.iter().map(|r| plan(r).unwrap()).collect();
        for p in &plans {
            let result = p.execute().unwrap();
            assert_eq!(result.observation, p.request().observation);
            assert_eq!(result.values(), &direct(p)[..7 + depth]);
        }
        batch(&mode, depth, 4096, &inputs, &plans);
        println!("ready");
        io::stdout().flush().unwrap();
        assert_eq!(lines.next().unwrap().unwrap(), "go");
        let wall = batch(&mode, depth, n, &inputs, &plans);
        println!(
            "{}",
            json!([
                wall,
                size_of::<Plan>(),
                size_of::<Receipt>(),
                size_of::<Value>(),
                size_of::<Op>(),
                size_of::<Kind>()
            ])
        );
        io::stdout().flush().unwrap();
    }
}
