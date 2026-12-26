//! E1 line-oriented release worker. All observation is outside the protected task.
use serde_json::{Value, json};
use std::{
    hint::black_box as opaque,
    io::{self, Write},
    time::Instant,
};

#[cfg(windows)]
fn cpu() -> u64 {
    #[link(name = "kernel32")]
    unsafe extern "system" {
        fn GetCurrentProcess() -> *mut std::ffi::c_void;
        fn GetProcessTimes(
            h: *mut std::ffi::c_void,
            c: *mut u64,
            e: *mut u64,
            k: *mut u64,
            u: *mut u64,
        ) -> i32;
    }
    let (mut c, mut e, mut k, mut u) = (0, 0, 0, 0);
    // SAFETY: live process pseudo-handle and four distinct aligned 8-byte FILETIMEs.
    assert_ne!(
        unsafe { GetProcessTimes(GetCurrentProcess(), &mut c, &mut e, &mut k, &mut u) },
        0
    );
    (k + u) * 100
}
#[cfg(not(windows))]
fn cpu() -> u64 {
    panic!("E1 requires the Windows process meter")
}

fn checked_sum(data: &[f64]) -> Result<f64, &'static str> {
    if !data.iter().all(|v| v.is_finite()) {
        return Err("invalid input");
    }
    let sum = data.iter().sum::<f64>();
    sum.is_finite().then_some(sum).ok_or("overflow")
}
fn sample(i: usize, phase: usize) -> bool {
    (i + phase).is_multiple_of(16)
}

fn measure(n: usize, arm: &str, phase: usize, task: impl Fn(usize)) -> Value {
    let queue = [opaque(&task as &dyn Fn(usize))];
    let mut log = Vec::with_capacity(128);
    let mut events = 0;
    let mut bytes = 0;
    let mut run = |count| match arm {
        "D" => {
            for i in 0..count {
                task(i)
            }
        }
        "M" | "R" => {
            for i in 0..count {
                queue[0](i)
            }
        }
        "S" | "F" => {
            for i in 0..count {
                if arm == "S" && !sample(i, phase) {
                    queue[0](i);
                    continue;
                }
                let start = Instant::now();
                let c = cpu();
                queue[0](i);
                let used = cpu() - c;
                let wall = start.elapsed().as_nanos();
                log.clear();
                serde_json::to_writer(&mut log, &(i, wall, used)).unwrap();
                bytes += opaque(&log).len();
                events += 1;
            }
        }
        _ => panic!("bad arm"),
    };
    // A separate invocation below warms the entire path.
    let c = cpu();
    let start = Instant::now();
    run(n);
    let wall = start.elapsed().as_nanos();
    let used = cpu() - c;
    json!([wall, used, events, bytes])
}
fn batch(n: usize, arm: &str, phase: usize, task: impl Fn(usize)) -> Value {
    measure(n.min(1024), arm, phase, &task);
    measure(n, arm, phase, &task)
}
fn job(name: &str, arm: &str, phase: usize, n: usize) -> Value {
    let data = vec![1.; 1024];
    let mut buf = Vec::with_capacity(128);
    let mut dest = vec![0.; 1024];
    let begin = Instant::now();
    macro_rules! probe {
        ($i:ident,$expr:expr) => {{
            let mut elapsed = 0;
            for count in [1024, n] {
                let start = Instant::now();
                for j in 0..count {
                    let $i = opaque(j);
                    opaque($expr);
                }
                elapsed = start.elapsed().as_nanos();
            }
            json!([elapsed, null, 0, 0])
        }};
    }
    match name {
        "noop" => probe!(i, i),
        "clock" => probe!(_i, Instant::now()),
        "counter" => probe!(_i, cpu()),
        "boundary" => probe!(_i, (cpu(), Instant::now(), Instant::now(), cpu())),
        "trace" => probe!(i, (i, "input.v1", "sum.v1", begin.elapsed().as_nanos())),
        "alloc" => probe!(_i, Vec::<u8>::with_capacity(opaque(8192))),
        "copy" => probe!(_i, {
            dest.copy_from_slice(opaque(&data));
            opaque(&dest);
        }),
        "validate" => probe!(_i, opaque(&data).iter().all(|x: &f64| x.is_finite())),
        "quota" => probe!(i, sample(i, phase)),
        "json" => probe!(i, {
            buf.clear();
            serde_json::to_writer(&mut buf, &(i, 1234, 100)).unwrap();
            opaque(&buf);
        }),
        "scalar" => batch(n, arm, phase, |i| {
            let x = opaque(i & 255) as f64;
            assert!(x.is_finite());
            assert_eq!(opaque(x * 2. + 1.), ((i & 255) * 2 + 1) as f64);
        }),
        "pipeline" => {
            let registry = ami::Registry::default();
            let req = ami::parse_request(include_str!("../../fixtures/converted.json")).unwrap();
            let bad =
                ami::parse_request(include_str!("../../fixtures/frame-mismatch.json")).unwrap();
            assert_eq!(
                ami::run(&bad, &registry).unwrap_err().code,
                "frame_mismatch"
            );
            batch(n, arm, phase, |_| {
                let r = ami::run(opaque(&req), &registry).unwrap();
                assert!((r.result.value - 2.).abs() < 1e-10);
                assert_eq!(r.result.unit, "deg");
                opaque(r);
            })
        }
        "16" | "1024" | "65536" => {
            let len = name.parse::<usize>().unwrap();
            let v = vec![1.; len];
            batch(n, arm, phase, |_| {
                assert_eq!(checked_sum(opaque(&v)), Ok(len as f64))
            })
        }
        _ => panic!("unknown workload"),
    }
}
fn main() {
    assert!(!opaque(cfg!(debug_assertions)), "build with --release");
    for line in io::stdin().lines() {
        let (name, arm, phase, n): (String, String, usize, usize) =
            serde_json::from_str(&line.unwrap()).unwrap();
        println!("{}", job(&name, &arm, phase, n));
        io::stdout().flush().unwrap();
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn protected() {
        assert!(checked_sum(&[f64::NAN]).is_err());
        assert!(checked_sum(&[f64::MAX; 2]).is_err());
        for p in 0..24 {
            assert_eq!((0..32).filter(|i| sample(*i, p)).count(), 2);
        }
    }
    #[cfg(windows)]
    #[test]
    fn arms() {
        for (a, count) in [("D", 0), ("M", 0), ("R", 0), ("F", 32), ("S", 2)] {
            assert_eq!(job("pipeline", a, 1, 32)[2], count);
        }
    }
}
