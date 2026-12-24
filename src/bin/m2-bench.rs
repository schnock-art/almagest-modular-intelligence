//! Separate executable: allocation counting is enabled only in the allocation pass.
use ami::m2::{self, Config, Decision, Input, Registry};
use serde_json::json;
use std::{
    alloc::{GlobalAlloc, Layout, System},
    hint::black_box,
    sync::atomic::{AtomicBool, AtomicU64, Ordering},
    time::Instant,
};

struct CountingAllocator;
static COUNTING: AtomicBool = AtomicBool::new(false);
static ALLOCS: AtomicU64 = AtomicU64::new(0);
static BYTES: AtomicU64 = AtomicU64::new(0);
unsafe impl GlobalAlloc for CountingAllocator {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        let ptr = unsafe { System.alloc(layout) };
        if !ptr.is_null() && COUNTING.load(Ordering::Relaxed) {
            ALLOCS.fetch_add(1, Ordering::Relaxed);
            BYTES.fetch_add(layout.size() as u64, Ordering::Relaxed);
        }
        ptr
    }
    unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) {
        unsafe { System.dealloc(ptr, layout) }
    }
    unsafe fn realloc(&self, ptr: *mut u8, layout: Layout, size: usize) -> *mut u8 {
        let result = unsafe { System.realloc(ptr, layout, size) };
        if !result.is_null() && COUNTING.load(Ordering::Relaxed) {
            ALLOCS.fetch_add(1, Ordering::Relaxed);
            BYTES.fetch_add(size as u64, Ordering::Relaxed);
        }
        result
    }
}
#[global_allocator]
static ALLOCATOR: CountingAllocator = CountingAllocator;

fn config(producer: &str) -> Config {
    Config {
        producer_a: producer.into(),
        producer_b: producer.into(),
        solver: "separation_arithmetic.v1".into(),
        threshold: 10.0,
        max_uncertainty: 4.0,
    }
}
fn input(i: usize) -> Input {
    Input {
        timestamp: ((i * 73 % 100000) as f64 + 0.37) * 16.0 / 100000.0,
        observation_id: "benchmark".into(),
    }
}
fn direct(t: f64, producer: &str) -> (f64, Decision) {
    // Independent direct evaluators, with the same sampled fixture as the modules.
    let samples = [
        0.0,
        0.3826834323650898,
        std::f64::consts::FRAC_1_SQRT_2,
        0.9238795325112867,
        1.0,
        0.9238795325112867,
        std::f64::consts::FRAC_1_SQRT_2,
        0.3826834323650898,
        0.0,
        -0.3826834323650898,
        -std::f64::consts::FRAC_1_SQRT_2,
        -0.9238795325112867,
        -1.0,
        -0.9238795325112867,
        -std::f64::consts::FRAC_1_SQRT_2,
        -0.3826834323650898,
        0.0,
    ];
    let value = |channel| {
        let x = (t + 4.0 * channel as f64) % 16.0;
        let y = match producer {
            "periodic_analytic.v1" => {
                return ((180.0 + 90.0 * (std::f64::consts::TAU * x / 16.0).sin()) / 360.0) * 360.0;
            }
            "linear_table.v1" => {
                let i = x.floor() as usize;
                samples[i] * (1.0 - (x - i as f64)) + samples[i + 1] * (x - i as f64)
            }
            "indexed_piecewise.v1" => {
                let i = x.floor() as usize;
                samples[i] + (samples[i + 1] - samples[i]) * (x - i as f64)
            }
            "relu_piecewise.v1" => {
                let mut y = samples[0] + (samples[1] - samples[0]) * x;
                for i in 1..16 {
                    y += (samples[i + 1] - 2.0 * samples[i] + samples[i - 1])
                        * (x - i as f64).max(0.0);
                }
                y
            }
            _ => unreachable!("producer validated at planning"),
        };
        180.0 + 90.0 * y
    };
    let a = value(0);
    let b = value(1);
    let d = (a - b).abs();
    let d = d.min(360.0 - d);
    let uncertainty = if producer == "periodic_analytic.v1" {
        3e-9
    } else {
        2.0 * (90.0 * (std::f64::consts::TAU / 16.0).powi(2) / 8.0 + 1e-9) + 1e-9
    };
    let decision = if d + uncertainty < 10.0 {
        Decision::Below
    } else if d - uncertainty >= 10.0 {
        Decision::AtOrAbove
    } else {
        Decision::Abstain
    };
    (d, decision)
}
fn allocs(f: impl FnOnce()) -> (u64, u64) {
    ALLOCS.store(0, Ordering::Relaxed);
    BYTES.store(0, Ordering::Relaxed);
    COUNTING.store(true, Ordering::SeqCst);
    f();
    COUNTING.store(false, Ordering::SeqCst);
    (
        ALLOCS.load(Ordering::Relaxed),
        BYTES.load(Ordering::Relaxed),
    )
}
fn reference(t: f64) -> f64 {
    let a = 180.0 + 90.0 * (std::f64::consts::PI * t / 8.0).sin();
    let b = 180.0 + 90.0 * (std::f64::consts::PI * (t + 4.0) / 8.0).sin();
    let d = (a - b).abs();
    d.min(360.0 - d)
}
fn main() {
    let args: Vec<_> = std::env::args().skip(1).collect();
    let allocation_only = args.iter().any(|arg| arg == "--allocations");
    let producer = args
        .windows(2)
        .find(|pair| pair[0] == "--producer")
        .map_or("periodic_analytic.v1", |pair| pair[1].as_str());
    let registry = Registry::default();
    let cfg = config(producer);
    let plan = m2::plan(&cfg, &registry).unwrap();
    let sizes = [1, 8, 64, 256, 1024, 16384, 100000];
    let mut reports = Vec::new();
    for size in sizes {
        let inputs: Vec<_> = (0..size).map(input).collect();
        let mut outputs = vec![None; size];
        let repetitions = (100000usize / size).max(1);
        let direct_alloc = allocs(|| {
            for item in &inputs {
                black_box(direct(black_box(item.timestamp), producer));
            }
        });
        let scalar_alloc = allocs(|| {
            for item in &inputs {
                black_box(m2::execute(item, &plan, &registry).unwrap());
            }
        });
        let batch_alloc = allocs(|| {
            m2::execute_batch(&inputs, &plan, &registry, &mut outputs).unwrap();
        });
        if allocation_only {
            reports.push(json!({"batch_size":size,"direct":{"allocations":direct_alloc.0,"allocated_bytes":direct_alloc.1},"scalar":{"allocations":scalar_alloc.0,"allocated_bytes":scalar_alloc.1},"batch":{"allocations":batch_alloc.0,"allocated_bytes":batch_alloc.1}}));
            continue;
        }
        for (item, actual) in inputs.iter().zip(&outputs) {
            let (d, decision) = direct(item.timestamp, producer);
            let actual = actual.as_ref().unwrap().as_ref().unwrap();
            assert!((d - actual.distance_deg).abs() < 1e-10);
            assert_eq!(decision, actual.decision);
        }
        let mut paths = Vec::new();
        for path in 0..3 {
            let mut samples = Vec::new();
            let mut expected = None;
            for _ in 0..5 {
                let start = Instant::now();
                let mut checksum = 0.0;
                for _ in 0..repetitions {
                    match path {
                        0 => {
                            for item in &inputs {
                                let (value, decision) = direct(black_box(item.timestamp), producer);
                                black_box(decision);
                                checksum += black_box(value);
                            }
                        }
                        1 => {
                            for item in &inputs {
                                let result =
                                    m2::execute(black_box(item), &plan, &registry).unwrap();
                                black_box(result.decision);
                                checksum += black_box(result.distance_deg);
                            }
                        }
                        _ => {
                            m2::execute_batch(black_box(&inputs), &plan, &registry, &mut outputs)
                                .unwrap();
                            for item in &outputs {
                                let result = item.as_ref().unwrap().as_ref().unwrap();
                                black_box(result.decision);
                                checksum += black_box(result.distance_deg);
                            }
                        }
                    }
                }
                let elapsed = start.elapsed().as_secs_f64() * 1e9 / (size * repetitions) as f64;
                if let Some(previous) = expected {
                    assert_eq!(previous, checksum);
                }
                expected = Some(checksum);
                samples.push(elapsed);
            }
            samples.sort_by(f64::total_cmp);
            let median = samples[2];
            paths.push(json!({"path":(["direct","scalar_pipeline","batch_pipeline"][path]),"median_ns_per_observation":median,"range_ns_per_observation":[samples[0],samples[4]],"throughput_per_second":1e9/median,"checksum":expected}));
        }
        let a = paths[0]["checksum"].as_f64().unwrap();
        for p in &paths[1..] {
            let b = p["checksum"].as_f64().unwrap();
            assert!((a - b).abs() <= 1e-7 * (size * repetitions) as f64);
        }
        reports.push(json!({"batch_size":size,"repetitions_per_sample":repetitions,"paths":paths}));
    }
    if allocation_only {
        println!(
            "{}",
            json!({"mode":"allocations", "producer":producer, "scope":"one caller-buffer batch, after setup", "reports":reports,"peak_memory_bytes":null,"peak_reason":"process peak memory not instrumented"})
        );
        return;
    }
    let start = Instant::now();
    for _ in 0..10000 {
        black_box(m2::plan(black_box(&cfg), &registry).unwrap());
    }
    let planning_ns = start.elapsed().as_secs_f64() * 1e9 / 10000.0;
    let table = m2::plan(&config("linear_table.v1"), &registry).unwrap();
    let mut quality = Vec::new();
    for producer in [
        "periodic_analytic.v1",
        "linear_table.v1",
        "relu_piecewise.v1",
        "indexed_piecewise.v1",
    ] {
        let selected = m2::plan(&config(producer), &registry).unwrap();
        let mut max_error: f64 = 0.0;
        let mut max_table_disagreement: f64 = 0.0;
        let mut decided = 0;
        let mut correct = 0;
        let mut abstained = 0;
        for i in 0..100000 {
            let item = input(i);
            let reference = reference(item.timestamp);
            let result = m2::execute(&item, &selected, &registry).unwrap();
            let table_result = m2::execute(&item, &table, &registry).unwrap();
            max_error = max_error.max((result.distance_deg - reference).abs());
            max_table_disagreement =
                max_table_disagreement.max((result.distance_deg - table_result.distance_deg).abs());
            if result.decision == Decision::Abstain {
                abstained += 1;
            } else {
                decided += 1;
                if (result.decision == Decision::Below) == (reference < 10.0) {
                    correct += 1;
                }
            }
        }
        quality.push(json!({"producer":producer,"attempts":100000,"max_distance_error_deg":max_error,"max_table_disagreement_deg":max_table_disagreement,"decided":decided,"correct_decisions":correct,"abstained":abstained,"failures":0}));
    }
    println!(
        "{}",
        json!({"mode":"timing", "producer":producer, "sequence":"t=((i*73 mod 100000)+0.37)*16/100000", "samples":5,"planning_ns_per_plan":planning_ns,"quality":quality,"reports":reports,"energy_joules":null,"energy_reason":"no meter available", "peak_memory_bytes":null,"peak_reason":"process peak memory not instrumented"})
    );
}
