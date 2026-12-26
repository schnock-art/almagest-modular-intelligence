//! E2 lifetime worker. All observation is outside the protected task.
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

mod profile;
use profile::*;
use serde::Serialize;

#[derive(Clone, Copy, Default, Serialize)]
struct Row {
    wall: u64,
    forecast: Option<EstimateV1>,
    measured: Option<u64>,
    events: usize,
    alarm: bool,
    calibration: bool,
}
struct Inputs {
    req: ami::Request,
    registry: ami::Registry,
    data: Vec<f64>,
}
fn task(key: KeyV1, x: &Inputs, i: usize, reps: usize) {
    match key.kernel {
        Kernel::Scalar => {
            let a = opaque(i & 255) as f64;
            assert!(a.is_finite());
            assert_eq!(opaque(a * 2. + 1.), ((i & 255) * 2 + 1) as f64);
        }
        Kernel::Converted => {
            let r = ami::run(opaque(&x.req), &x.registry).unwrap();
            assert_eq!(r.result.unit, "deg");
            assert!((r.result.value - 2.).abs() < 1e-10);
            opaque(r);
        }
        Kernel::Sum(width) => {
            for _ in 0..reps {
                assert_eq!(checked_sum(opaque(&x.data[..width])), Ok(width as f64));
            }
        }
    }
}
fn execute(
    key: KeyV1,
    plan: PlanV1,
    work: impl Fn(usize),
    buf: &mut Vec<u8>,
) -> (Option<MeasuredNs>, usize) {
    let mut events = 0;
    let start = plan.watch.then(Instant::now);
    if let Some(step) = plan.interval {
        for i in 0..key.count {
            if i.is_multiple_of(step) {
                let t = Instant::now();
                let c = cpu();
                work(i);
                let used = cpu() - c;
                let wall = t.elapsed().as_nanos();
                buf.clear();
                serde_json::to_writer(&mut *buf, &(i, wall, used)).unwrap();
                opaque(&*buf);
                events += 1;
            } else {
                work(i)
            }
        }
    } else {
        for i in 0..key.count {
            work(i)
        }
    }
    (
        start.map(|t| MeasuredNs(t.elapsed().as_nanos() as u64)),
        events,
    )
}
fn history(id: usize, i: usize) -> (KeyV1, usize) {
    use Kernel::*;
    let (kernel, count) = match id {
        0 => (Scalar, 8192),
        1 => (Converted, 1024),
        2 => {
            let (k, n) = [
                (Sum(16), 4096),
                (Converted, 512),
                (Sum(1024), 64),
                (Sum(65536), 2),
            ][i % 4];
            (k, n * (1 + i / 4 % 2))
        }
        _ => (Sum(257), 512),
    };
    (
        KeyV1 {
            kernel,
            count,
            revision: 1 + u8::from(id == 3 && i >= 16),
        },
        if id == 3 && i >= 32 { 3 } else { 1 },
    )
}
const LENGTHS: [usize; 4] = [4, 32, 48, 48];
fn suite(x: &Inputs, policy: Policy, seed: u32, rows: &mut [Row; 132]) -> [u64; 4] {
    let mut offset = 0;
    std::array::from_fn(|id| {
        let begin = Instant::now();
        {
            let mut memory = MemoryV1::new(policy, seed);
            let mut buf = Vec::new();
            for i in 0..LENGTHS[id] {
                let (key, reps) = history(id, i);
                let t = Instant::now();
                let plan = memory.schedule(key, false);
                let (measurement, events) = execute(key, plan, |j| task(key, x, j, reps), &mut buf);
                let measured = measurement.as_ref().map(|m| m.0);
                let alarm = memory.finish(plan, measurement);
                rows[offset] = Row {
                    wall: t.elapsed().as_nanos() as u64,
                    forecast: plan.prediction,
                    measured,
                    events,
                    alarm,
                    calibration: plan.calibration,
                };
                offset += 1;
            }
        }
        begin.elapsed().as_nanos() as u64
    })
}
fn diagnostic(policy: Policy) -> Value {
    let key = history(1, 0).0;
    let mut m = MemoryV1::new(policy, 1);
    let p = m.schedule(key, false);
    if p.watch {
        m.finish(p, Some(MeasuredNs(60000)));
    }
    let start = Instant::now();
    for _ in 0..50000 {
        opaque(m.schedule(opaque(key), false));
    }
    let lookup = start.elapsed().as_nanos();
    let start = Instant::now();
    for _ in 0..50000 {
        let mut fresh = MemoryV1::new(opaque(policy), 1);
        let p = fresh.schedule(opaque(key), false);
        if p.watch {
            fresh.finish(p, Some(MeasuredNs(60000)));
        }
        opaque(&fresh);
    }
    json!([lookup, start.elapsed().as_nanos(), size_of::<MemoryV1>()])
}
fn main() {
    assert!(!opaque(cfg!(debug_assertions)));
    let x = Inputs {
        req: ami::parse_request(include_str!("../../../fixtures/converted.json")).unwrap(),
        registry: ami::Registry::default(),
        data: vec![1.; 65536],
    };
    let bad = ami::parse_request(include_str!("../../../fixtures/frame-mismatch.json")).unwrap();
    assert_eq!(
        ami::run(&bad, &x.registry).unwrap_err().code,
        "frame_mismatch"
    );
    let mut rows = [Row::default(); 132];
    let mut lines = io::stdin().lines();
    while let Some(line) = lines.next() {
        let (policy, seed): (Policy, u32) = serde_json::from_str(&line.unwrap()).unwrap();
        suite(&x, policy, seed, &mut rows);
        let diag = diagnostic(policy);
        println!("ready");
        io::stdout().flush().unwrap();
        assert_eq!(lines.next().unwrap().unwrap(), "go");
        let mut times = [[0; 4]; 16];
        let mut spare = rows;
        let c = cpu();
        let t = Instant::now();
        for (i, time) in times.iter_mut().enumerate() {
            *time = suite(
                &x,
                policy,
                seed + i as u32,
                if i == 0 { &mut rows } else { &mut spare },
            );
            opaque(&spare);
        }
        let wall = t.elapsed().as_nanos();
        let used = cpu() - c;
        println!("done");
        io::stdout().flush().unwrap();
        assert_eq!(lines.next().unwrap().unwrap(), "report");
        println!(
            "{}",
            json!({"wall":wall,"cpu":used,"rows":rows.as_slice(),"times":times,"diag":diag})
        );
        io::stdout().flush().unwrap();
    }
}
