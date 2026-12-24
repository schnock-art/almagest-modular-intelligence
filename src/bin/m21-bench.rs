//! Timing and allocation passes for M2.1; each batch size covers the same full domain.
use ami::m2::Decision;
use ami::m21::{self, Config, Input, Plan, Stage, TrustPolicy};
use serde_json::json;
use std::{
    alloc::{GlobalAlloc, Layout, System},
    hint::black_box,
    sync::atomic::{AtomicBool, AtomicU64, Ordering},
    time::Instant,
};

struct Counter;
static ENABLED: AtomicBool = AtomicBool::new(false);
static ALLOCS: AtomicU64 = AtomicU64::new(0);
static BYTES: AtomicU64 = AtomicU64::new(0);
unsafe impl GlobalAlloc for Counter {
    unsafe fn alloc(&self, l: Layout) -> *mut u8 {
        let p = unsafe { System.alloc(l) };
        if !p.is_null() && ENABLED.load(Ordering::Relaxed) {
            ALLOCS.fetch_add(1, Ordering::Relaxed);
            BYTES.fetch_add(l.size() as u64, Ordering::Relaxed);
        }
        p
    }
    unsafe fn dealloc(&self, p: *mut u8, l: Layout) {
        unsafe { System.dealloc(p, l) }
    }
    unsafe fn realloc(&self, p: *mut u8, l: Layout, n: usize) -> *mut u8 {
        let q = unsafe { System.realloc(p, l, n) };
        if !q.is_null() && ENABLED.load(Ordering::Relaxed) {
            ALLOCS.fetch_add(1, Ordering::Relaxed);
            BYTES.fetch_add(n as u64, Ordering::Relaxed);
        }
        q
    }
}
#[global_allocator]
static ALLOCATOR: Counter = Counter;
fn count(f: impl FnOnce()) -> (u64, u64) {
    ALLOCS.store(0, Ordering::Relaxed);
    BYTES.store(0, Ordering::Relaxed);
    ENABLED.store(true, Ordering::SeqCst);
    f();
    ENABLED.store(false, Ordering::SeqCst);
    (
        ALLOCS.load(Ordering::Relaxed),
        BYTES.load(Ordering::Relaxed),
    )
}
fn policy() -> TrustPolicy {
    TrustPolicy {
        accept_conditional_floating_point: true,
        accept_empirical: false,
        accept_external: false,
    }
}
fn config(stages: Vec<Stage>) -> Config {
    Config {
        budget: stages.len(),
        stages,
        threshold_deg: 10.0,
        max_uncertainty_deg: 4.0,
        trust: policy(),
    }
}
fn direct(t: f64) -> f64 {
    let a = 180.0 + 90.0 * (std::f64::consts::PI * t / 8.0).sin();
    let b = 180.0 + 90.0 * (std::f64::consts::PI * (t + 4.0) / 8.0).sin();
    let d = (a - b).abs();
    d.min(360.0 - d)
}
#[allow(clippy::too_many_arguments)]
fn run<'a>(
    mode: usize,
    inputs: &'a [Input],
    batch_size: usize,
    fixed: &Plan,
    adaptive: &Plan,
    analytic: &Plan,
    forced: &Plan,
    output: &mut [Option<Result<m21::AdaptiveResult<'a>, m21::Error>>],
) -> f64 {
    let mut sum = 0.0;
    for chunk in inputs.chunks(batch_size) {
        match mode {
            0 => {
                for item in chunk {
                    let d = direct(black_box(item.timestamp));
                    black_box(ami::m2::classify(d, 3e-9, 10.0, 4.0));
                    sum += black_box(d);
                }
            }
            1 => {
                for item in chunk {
                    let r = m21::execute(black_box(item), fixed).unwrap();
                    black_box(r.decision);
                    sum += black_box(r.attempts[r.attempts_used - 1].unwrap().distance_deg);
                }
            }
            _ => {
                let p = match mode {
                    2 => fixed,
                    3 => adaptive,
                    4 => analytic,
                    _ => forced,
                };
                let slots = &mut output[..chunk.len()];
                m21::execute_batch(black_box(chunk), p, slots).unwrap();
                for r in slots {
                    let r = r.as_ref().unwrap().as_ref().unwrap();
                    black_box(r.decision);
                    sum += black_box(r.attempts[r.attempts_used - 1].unwrap().distance_deg);
                }
            }
        }
    }
    black_box(sum)
}
fn main() {
    let plan_allocations = count(|| {
        black_box(
            m21::plan(&config(vec![
                Stage::Table(16),
                Stage::Table(256),
                Stage::Analytic,
            ]))
            .unwrap(),
        );
    });
    let input_allocations = count(|| {
        black_box(
            (0..100000)
                .map(|i| Input {
                    timestamp: ((i * 7919 % 100000) as f64 + 0.5) * 16.0 / 100000.0,
                    observation_id: "benchmark".into(),
                })
                .collect::<Vec<_>>(),
        );
    });
    let start = Instant::now();
    let fixed = m21::plan(&config(vec![Stage::Table(16)])).unwrap();
    let adaptive = m21::plan(&config(vec![
        Stage::Table(16),
        Stage::Table(256),
        Stage::Analytic,
    ]))
    .unwrap();
    let analytic = m21::plan(&config(vec![Stage::Analytic])).unwrap();
    let mut forced_config = config(vec![Stage::Table(16), Stage::Analytic]);
    forced_config.max_uncertainty_deg = 1e-6;
    let forced = m21::plan(&forced_config).unwrap();
    let plan_setup_ns = start.elapsed().as_nanos();
    let start = Instant::now();
    let inputs: Vec<_> = (0..100000)
        .map(|i| Input {
            timestamp: ((i * 7919 % 100000) as f64 + 0.5) * 16.0 / 100000.0,
            observation_id: "benchmark".into(),
        })
        .collect();
    let input_setup_ns = start.elapsed().as_nanos();
    let mut quality = Vec::new();
    for (name, p) in [
        ("fixed", &fixed),
        ("adaptive", &adaptive),
        ("analytic", &analytic),
        ("forced_fallback", &forced),
    ] {
        let (mut decided, mut abstain, mut wrong, mut fallback, mut analytic_fallback) =
            (0, 0, 0, 0, 0);
        let mut max_error: f64 = 0.0;
        for input in &inputs {
            let r = m21::execute(input, p).unwrap();
            let last = r.attempts[r.attempts_used - 1].unwrap();
            let truth = direct(input.timestamp);
            max_error = max_error.max((last.distance_deg - truth).abs());
            if r.attempts_used > 1 {
                fallback += 1;
            }
            if r.attempts_used > 1 && last.stage == Stage::Analytic {
                analytic_fallback += 1;
            }
            if r.decision == Decision::Abstain {
                abstain += 1;
            } else {
                decided += 1;
                if (r.decision == Decision::Below) != (truth < 10.0) {
                    wrong += 1;
                }
            }
        }
        quality.push(json!({"path":name,"attempts":inputs.len(),"decided":decided,"abstained":abstain,"incorrect":wrong,"fallbacks":fallback,"analytic_fallbacks":analytic_fallback,"max_disagreement_deg":max_error}));
    }
    let mut reports = Vec::new();
    for batch_size in [1, 8, 64, 256, 1024, 16384, 100000] {
        let output_allocations = count(|| {
            black_box(vec![
                None::<Result<m21::AdaptiveResult<'static>, m21::Error>>;
                batch_size
            ]);
        });
        let output_start = Instant::now();
        let mut output = vec![None; batch_size];
        let output_setup_ns = output_start.elapsed().as_nanos();
        let mut allocation = Vec::new();
        for mode in 0..6 {
            let (calls, bytes) = count(|| {
                black_box(run(
                    mode,
                    &inputs,
                    batch_size,
                    &fixed,
                    &adaptive,
                    &analytic,
                    &forced,
                    &mut output,
                ));
            });
            allocation.push(json!({"calls":calls,"bytes":bytes}));
        }
        let mut samples: [Vec<f64>; 6] = Default::default();
        let mut checksums: [Option<f64>; 6] = [None; 6];
        for round in 0..7 {
            for offset in 0..6 {
                let mode = (round + offset) % 6;
                let start = Instant::now();
                let checksum = black_box(run(
                    mode,
                    &inputs,
                    batch_size,
                    &fixed,
                    &adaptive,
                    &analytic,
                    &forced,
                    &mut output,
                ));
                samples[mode].push(start.elapsed().as_secs_f64() * 1e9 / inputs.len() as f64);
                if let Some(previous) = checksums[mode] {
                    assert_eq!(checksum, previous);
                }
                checksums[mode] = Some(checksum);
            }
        }
        assert_eq!(checksums[1], checksums[2]);
        let names = [
            "direct_analytic",
            "scalar_fixed16",
            "batch_fixed16",
            "batch_adaptive",
            "batch_analytic",
            "batch_forced_fallback",
        ];
        let paths:Vec<_>=(0..6).map(|i| { let mut s=samples[i].clone(); s.sort_by(f64::total_cmp); let median=s[3]; let successes=if i==0 { inputs.len() as u64 } else { let q=if i==1||i==2 { 0 } else if i==3 { 1 } else if i==4 { 2 } else { 3 }; quality[q]["decided"].as_u64().unwrap() - quality[q]["incorrect"].as_u64().unwrap() }; json!({"path":names[i],"checksum":checksums[i],"median_ns_per_observation":median,"min_ns_per_observation":s[0],"max_ns_per_observation":s[6],"samples_ns_per_observation":samples[i],"throughput_observations_per_second":1e9/median,"ns_per_successful_decision":if successes==0 { None } else { Some(median*inputs.len() as f64/successes as f64) },"allocations":allocation[i]}) }).collect();
        reports.push(
            json!({"batch_size":batch_size,"observations_per_sample":inputs.len(),"output_setup_ns":output_setup_ns,"output_allocations":{"calls":output_allocations.0,"bytes":output_allocations.1},"paths":paths}),
        );
    }
    println!(
        "{}",
        json!({"sequence":"t=((i*7919 mod 100000)+0.5)*16/100000, i=0..100000", "order":"seven rounds, rotating six paths", "plan_setup_ns":plan_setup_ns, "input_construction_ns":input_setup_ns,"adaptive_plan_allocations":{"calls":plan_allocations.0,"bytes":plan_allocations.1},"input_allocations":{"calls":input_allocations.0,"bytes":input_allocations.1}, "sample_storage_bytes":{"fixed":fixed.sample_storage_bytes(),"adaptive":adaptive.sample_storage_bytes(),"analytic":analytic.sample_storage_bytes(),"forced_fallback":forced.sample_storage_bytes()},"quality":quality,"reports":reports,"energy_joules":null,"energy_reason":"no meter available","peak_memory_bytes":null})
    );
}
