//! Development-selection-only Rust timing. No reserved scenes are constructed.
use ami::{
    m2::Decision,
    m3::{self, InputMode, RadiusMode},
    m31_data::{self, Role},
    m31_model::{Artifact, Wrapper},
    m301::{self, Control, Transform},
};
use serde_json::{Value, json};
use std::{
    alloc::{GlobalAlloc, Layout, System},
    hint::black_box,
    sync::atomic::{AtomicBool, AtomicUsize, Ordering},
    time::Instant,
};
struct Counting;
static COUNTING: AtomicBool = AtomicBool::new(false);
static ALLOCS: AtomicUsize = AtomicUsize::new(0);
static BYTES: AtomicUsize = AtomicUsize::new(0);
unsafe impl GlobalAlloc for Counting {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        if COUNTING.load(Ordering::Relaxed) {
            ALLOCS.fetch_add(1, Ordering::Relaxed);
            BYTES.fetch_add(layout.size(), Ordering::Relaxed);
        }
        unsafe { System.alloc(layout) }
    }
    unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) {
        unsafe { System.dealloc(ptr, layout) }
    }
    unsafe fn realloc(&self, ptr: *mut u8, layout: Layout, size: usize) -> *mut u8 {
        if COUNTING.load(Ordering::Relaxed) {
            ALLOCS.fetch_add(1, Ordering::Relaxed);
            BYTES.fetch_add(size, Ordering::Relaxed);
        }
        unsafe { System.realloc(ptr, layout, size) }
    }
}
#[global_allocator]
static ALLOCATOR: Counting = Counting;

fn timed<F: FnMut()>(mut f: F) -> f64 {
    let mut samples = [0.0; 5];
    for value in &mut samples {
        let start = Instant::now();
        f();
        *value = start.elapsed().as_nanos() as f64 / 160.0;
    }
    samples.sort_by(f64::total_cmp);
    samples[2]
}
fn array(v: &Value) -> [f64; 2] {
    [v[0].as_f64().unwrap(), v[1].as_f64().unwrap()]
}
fn main() {
    let path = std::env::args().nth(1).expect("results JSON");
    let doc: Value = serde_json::from_slice(&std::fs::read(path).unwrap()).unwrap();
    let mut results = Vec::new();
    for r in doc["results"].as_array().unwrap() {
        if r["status"] != "ok" || r["shuffled"] == true {
            continue;
        }
        let condition = r["condition"].as_str().unwrap();
        let parts: Vec<_> = condition.split("__").collect();
        let transform = match parts[0] {
            "identity" => Transform::Identity,
            "independent_rotations" => Transform::IndependentRotations,
            "linear_mix" => Transform::LinearMix,
            "nonlinear_shear" => Transform::NonlinearShear,
            _ => panic!("unknown transform"),
        };
        let radius = if parts[1] == "fixed" {
            RadiusMode::Fixed
        } else {
            RadiusMode::Variable
        };
        let mode = if parts[2] == "continuous" {
            InputMode::Continuous
        } else {
            InputMode::Quantized
        };
        let scenes = m31_data::scenes(Role::Selection, radius);
        assert_eq!(scenes.len(), 160);
        let index = m3::IndexedAdapter::default();
        let artifact: Artifact =
            serde_json::from_slice(&std::fs::read(r["artifact"].as_str().unwrap()).unwrap())
                .unwrap();
        let bind = artifact.bind().unwrap();
        let wrapper = Wrapper {
            calibration_deg: array(&r["calibration_max_per_pointer_deg"]),
            training_norm_min: array(&r["training_norm_min"]),
            training_norm_max: array(&r["training_norm_max"]),
        };
        let prepared: Vec<_> = scenes
            .iter()
            .map(|s| {
                let source = m3::source(s, mode);
                let input = m301::encode(&source, transform).unwrap().candidate().values;
                (source, input)
            })
            .collect();
        let adapter = timed(|| {
            for (_, input) in &prepared {
                let _ = black_box(bind.infer(black_box(*input)));
            }
        });
        let mut outcomes = vec![Decision::Abstain; scenes.len()];
        let mut evaluate = |protected: bool| {
            for (slot, s) in outcomes.iter_mut().zip(&scenes) {
                let source = m3::source(black_box(s), mode);
                let input = m301::encode(&source, transform).unwrap().candidate().values;
                *slot = black_box(
                    wrapper
                        .run(&bind, input, &source, &index, protected)
                        .decision,
                );
            }
            black_box(&outcomes);
        };
        let raw = timed(|| evaluate(false));
        let protected = timed(|| evaluate(true));
        ALLOCS.store(0, Ordering::Relaxed);
        BYTES.store(0, Ordering::Relaxed);
        COUNTING.store(true, Ordering::Relaxed);
        evaluate(true);
        COUNTING.store(false, Ordering::Relaxed);
        let allocation_count = ALLOCS.load(Ordering::Relaxed);
        let allocation_bytes = BYTES.load(Ordering::Relaxed);
        let mut batch_inputs = prepared.clone();
        let mut batch_outputs = vec![
            ami::m31_model::Outcome {
                decision: Decision::Abstain,
                fallback: false
            };
            scenes.len()
        ];
        let batch = timed(|| {
            for (slot, s) in batch_inputs.iter_mut().zip(&scenes) {
                let source = m3::source(black_box(s), mode);
                let input = m301::encode(&source, transform).unwrap().candidate().values;
                *slot = (source, input);
            }
            wrapper
                .run_batch(&bind, &batch_inputs, &index, true, &mut batch_outputs)
                .unwrap();
            black_box(&batch_outputs);
        });
        let source_baseline = timed(|| {
            for s in &scenes {
                let source = m3::source(black_box(s), mode);
                black_box(m3::run(&source, m3::Route::Normalize, &index));
            }
        });
        let inverse_baseline = timed(|| {
            for s in &scenes {
                let source = m3::source(black_box(s), mode);
                let encoded = m301::encode(&source, transform).unwrap();
                black_box(
                    m301::evaluate(&source, &encoded, Control::KnownInverse, &index).decision,
                );
            }
        });
        let indexed_baseline = timed(|| {
            for s in &scenes {
                let source = m3::source(black_box(s), mode);
                let encoded = m301::encode(&source, transform).unwrap();
                black_box(
                    m301::evaluate(&source, &encoded, Control::IndexedInverse, &index).decision,
                );
            }
        });
        let uncorrected_baseline = timed(|| {
            for s in &scenes {
                let source = m3::source(black_box(s), mode);
                let encoded = m301::encode(&source, transform).unwrap();
                black_box(m301::evaluate(&source, &encoded, Control::Uncorrected, &index).decision);
            }
        });
        let atan2_baseline = timed(|| {
            for s in &scenes {
                let source = m3::source(black_box(s), mode);
                black_box(m3::run(&source, m3::Route::Atan2, &index));
            }
        });
        let constant_baseline = timed(|| {
            for s in &scenes {
                let source = m3::source(black_box(s), mode);
                let encoded = m301::encode(&source, transform).unwrap();
                black_box(m301::evaluate(&source, &encoded, Control::Constant, &index).decision);
            }
        });
        let mut correct = 0usize;
        let mut incorrect = 0usize;
        let mut abstain = 0usize;
        let mut fallback = 0usize;
        for ((source, input), s) in prepared.iter().zip(&scenes) {
            let out = wrapper.run(&bind, *input, source, &index, true);
            fallback += usize::from(out.fallback);
            match (out.decision, s.label_below_10_deg) {
                (Decision::Abstain, Some(_)) => abstain += 1,
                (Decision::Below, Some(v)) => {
                    if v {
                        correct += 1
                    } else {
                        incorrect += 1
                    }
                }
                (Decision::AtOrAbove, Some(v)) => {
                    if v {
                        incorrect += 1
                    } else {
                        correct += 1
                    }
                }
                _ => (),
            }
        }
        results.push(json!({"condition":condition,"artifact":r["artifact"],"adapter_only_ns_per_observation":adapter,"raw_end_to_end_ns_per_observation":raw,"protected_end_to_end_ns_per_observation":protected,"protected_batch_ns_per_observation":batch,"source_normalization_ns_per_observation":source_baseline,"known_inverse_ns_per_observation":inverse_baseline,"indexed_inverse_ns_per_observation":indexed_baseline,"uncorrected_ns_per_observation":uncorrected_baseline,"atan2_ns_per_observation":atan2_baseline,"constant_ns_per_observation":constant_baseline,"protected_correct":correct,"protected_incorrect":incorrect,"protected_abstain":abstain,"fallback":fallback,"protected_ns_per_correct":if correct==0 {None} else {Some(protected*160.0/correct as f64)},"allocation_count_per_160":allocation_count,"allocated_bytes_per_160":allocation_bytes,"repetitions":5,"observations":160,"parameter_bytes":artifact.parameter_count()*8}));
    }
    println!(
        "{}",
        json!({"schema":"ami.m31.rust-benchmark.v1","results":results})
    );
}
