//! Development-only baseline measurements; this program cannot open sealed splits.
use ami::{
    m2::Decision,
    m3::{self, IndexedAdapter, InputMode, Observation, RadiusMode, Route, Scene, Split},
};
use serde_json::{Value, json};
use std::{
    alloc::{GlobalAlloc, Layout, System},
    collections::{HashMap, HashSet},
    hint::black_box,
    sync::atomic::{AtomicBool, AtomicU64, Ordering},
    time::Instant,
};

struct Counter;
static ENABLED: AtomicBool = AtomicBool::new(false);
static COUNT: AtomicU64 = AtomicU64::new(0);
static BYTES: AtomicU64 = AtomicU64::new(0);
unsafe impl GlobalAlloc for Counter {
    unsafe fn alloc(&self, l: Layout) -> *mut u8 {
        let p = unsafe { System.alloc(l) };
        if !p.is_null() && ENABLED.load(Ordering::Relaxed) {
            COUNT.fetch_add(1, Ordering::Relaxed);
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
            COUNT.fetch_add(1, Ordering::Relaxed);
            BYTES.fetch_add(n as u64, Ordering::Relaxed);
        }
        q
    }
}
#[global_allocator]
static ALLOC: Counter = Counter;
fn allocations(f: impl FnOnce()) -> (u64, u64) {
    COUNT.store(0, Ordering::Relaxed);
    BYTES.store(0, Ordering::Relaxed);
    ENABLED.store(true, Ordering::SeqCst);
    f();
    ENABLED.store(false, Ordering::SeqCst);
    (COUNT.load(Ordering::Relaxed), BYTES.load(Ordering::Relaxed))
}
fn key(v: &Observation) -> [u64; 6] {
    [
        v.xy_px[0][0].to_bits(),
        v.xy_px[0][1].to_bits(),
        v.xy_px[1][0].to_bits(),
        v.xy_px[1][1].to_bits(),
        v.error_radius_px[0].to_bits(),
        v.error_radius_px[1].to_bits(),
    ]
}
fn collisions(scenes: &[Scene], input_mode: InputMode) -> Value {
    let mut groups: HashMap<[u64; 6], [u64; 2]> = HashMap::new();
    for scene in scenes {
        if let Some(label) = scene.label_below_10_deg {
            groups
                .entry(key(&m3::source(scene, input_mode)))
                .or_default()[label as usize] += 1;
        }
    }
    let mut duplicate_groups = 0;
    let mut duplicate_observations = 0;
    let mut conflicting_groups = 0;
    let mut conflicting_observations = 0;
    let mut irreducible = 0;
    let mut labelled = 0;
    for [negative, positive] in groups.values().copied() {
        let count = negative + positive;
        labelled += count;
        if count > 1 {
            duplicate_groups += 1;
            duplicate_observations += count;
        }
        if negative > 0 && positive > 0 {
            conflicting_groups += 1;
            conflicting_observations += count;
            irreducible += negative.min(positive);
        }
    }
    json!({"labelled_observations":labelled,"distinct_inputs":groups.len(),"duplicate_input_groups":duplicate_groups,"observations_in_duplicate_groups":duplicate_observations,"conflicting_input_groups":conflicting_groups,"observations_in_conflicting_groups":conflicting_observations,"minimum_deterministic_errors":irreducible,"empirical_error_floor":irreducible as f64/labelled as f64,"label_aware_oracle_coverage":(labelled-conflicting_observations) as f64/labelled as f64,"label_aware_oracle_accuracy":1.0})
}
fn development_overlap(radius: RadiusMode, input_mode: InputMode) -> Value {
    let train = m3::generate_development(Split::Train, radius).unwrap();
    let validation = m3::generate_development(Split::Validation, radius).unwrap();
    let keys: HashSet<_> = train
        .iter()
        .filter(|s| s.label_below_10_deg.is_some())
        .map(|s| key(&m3::source(s, input_mode)))
        .collect();
    let mut overlapping = 0;
    let mut unique = HashSet::new();
    for scene in validation.iter().filter(|s| s.label_below_10_deg.is_some()) {
        let k = key(&m3::source(scene, input_mode));
        if keys.contains(&k) {
            overlapping += 1;
            unique.insert(k);
        }
    }
    json!({"validation_labelled_observations_with_training_input":overlapping,"distinct_overlapping_inputs":unique.len()})
}
fn dataset_stats(scenes: &[Scene]) -> Value {
    let (mut min, mut max) = (180.0_f64, 0.0_f64);
    let (mut positive, mut negative, mut degenerate) = (0, 0, 0);
    for s in scenes {
        if let Some(label) = s.label_below_10_deg {
            if label {
                positive += 1;
            } else {
                negative += 1;
            }
            let d = (s.angle_rad[0] - s.angle_rad[1])
                .abs()
                .rem_euclid(std::f64::consts::TAU);
            let d = d.min(std::f64::consts::TAU - d).to_degrees();
            min = min.min(d);
            max = max.max(d);
        } else {
            degenerate += 1;
        }
    }
    json!({"positive":positive,"negative":negative,"degenerate":degenerate,"minimum_separation_deg":min,"maximum_separation_deg":max})
}
fn stats(scenes: &[Scene], input_mode: InputMode, route: Route, index: &IndexedAdapter) -> Value {
    let (
        mut positive,
        mut negative,
        mut unlabelled,
        mut correct,
        mut wrong,
        mut abstain,
        mut invalid_decisions,
    ) = (0, 0, 0, 0, 0, 0, 0);
    let (mut near, mut near_correct, mut near_wrong, mut near_abstain) = (0, 0, 0, 0);
    let mut max_adapter_disagreement: f64 = 0.0;
    let mut max_source_feature_error: f64 = 0.0;
    for scene in scenes {
        let input = m3::source(scene, input_mode);
        let decision = m3::run(&input, route, index);
        if let Some(features) = m3::adapt(&input, route, index) {
            if let Some(reference) = m3::adapt(&input, Route::Normalize, index) {
                for pointer in 0..2 {
                    for axis in 0..2 {
                        max_adapter_disagreement = max_adapter_disagreement.max(
                            (features.cos_sin[pointer][axis] - reference.cos_sin[pointer][axis])
                                .abs(),
                        );
                    }
                }
            }
            for pointer in 0..2 {
                let gt = [
                    scene.angle_rad[pointer].cos(),
                    scene.angle_rad[pointer].sin(),
                ];
                for (axis, val) in gt.iter().enumerate() {
                    max_source_feature_error =
                        max_source_feature_error.max((features.cos_sin[pointer][axis] - val).abs());
                }
            }
        }
        if let Some(label) = scene.label_below_10_deg {
            if label {
                positive += 1
            } else {
                negative += 1
            };
            let diff = (scene.angle_rad[0] - scene.angle_rad[1])
                .abs()
                .rem_euclid(std::f64::consts::TAU);
            let separation = diff.min(std::f64::consts::TAU - diff).to_degrees();
            let is_near = (separation - 10.0).abs() <= 0.1;
            if is_near {
                near += 1;
            }
            if decision == Decision::Abstain {
                abstain += 1;
                if is_near {
                    near_abstain += 1;
                }
            } else if (decision == Decision::Below) == label {
                correct += 1;
                if is_near {
                    near_correct += 1;
                }
            } else {
                wrong += 1;
                if is_near {
                    near_wrong += 1;
                }
            }
        } else {
            unlabelled += 1;
            if decision != Decision::Abstain {
                invalid_decisions += 1;
            }
        }
    }
    let labelled = positive + negative;
    let decided = correct + wrong;
    json!({"attempts":scenes.len(),"labelled":labelled,"positive":positive,"negative":negative,"unlabelled_degenerate":unlabelled,"unlabelled_decisions":invalid_decisions,"correct":correct,"incorrect":wrong,"abstain":abstain,"coverage":decided as f64/labelled as f64,"accuracy_when_decided":if decided>0 {Some(correct as f64/decided as f64)} else {None},"near_threshold":{"count":near,"correct":near_correct,"incorrect":near_wrong,"abstain":near_abstain},"max_feature_difference_from_normalization":if route==Route::AlwaysAbove {None}else{Some(max_adapter_disagreement)},"max_feature_difference_from_ground_truth":if route==Route::AlwaysAbove {None}else{Some(max_source_feature_error)}})
}
#[allow(clippy::too_many_arguments)]
fn execute(
    mode: usize,
    scenes: &[Scene],
    inputs: &[Observation],
    input_mode: InputMode,
    route: Route,
    index: &IndexedAdapter,
    buffer: &mut [Observation],
    output: &mut [Decision],
    repeat: usize,
) -> u64 {
    let mut checksum = 0u64;
    for _ in 0..repeat {
        match mode {
            0 => {
                for input in inputs {
                    if let Some(v) = m3::adapt(black_box(input), route, index) {
                        for value in v
                            .cos_sin
                            .into_iter()
                            .flatten()
                            .chain(v.angle_uncertainty_deg)
                        {
                            checksum = checksum.wrapping_add(black_box(value.to_bits()));
                        }
                    }
                }
            }
            1 => {
                for scene in scenes {
                    let input = m3::source(black_box(scene), input_mode);
                    checksum =
                        checksum.wrapping_add(black_box(m3::run(&input, route, index) as u64));
                }
            }
            _ => {
                for (scene, slot) in scenes.iter().zip(buffer.iter_mut()) {
                    *slot = m3::source(black_box(scene), input_mode);
                }
                m3::run_batch(buffer, route, index, output).unwrap();
                for v in output.iter() {
                    checksum = checksum.wrapping_add(black_box(*v as u64));
                }
            }
        }
    }
    black_box(checksum)
}
fn main() {
    let start = Instant::now();
    let index = IndexedAdapter::default();
    let index_setup_ns = start.elapsed().as_nanos();
    let mut reports = Vec::new();
    for split in [Split::Train, Split::Validation] {
        for radius in [RadiusMode::Fixed, RadiusMode::Variable] {
            let start = Instant::now();
            let scenes = m3::generate_development(split, radius).unwrap();
            let dataset_setup_ns = start.elapsed().as_nanos();
            for input_mode in [InputMode::Continuous, InputMode::Quantized] {
                let inputs: Vec<_> = scenes.iter().map(|s| m3::source(s, input_mode)).collect();
                let mut buffer = inputs.clone();
                let mut output = vec![Decision::Abstain; inputs.len()];
                let mut paths = Vec::new();
                for route in [
                    Route::Atan2,
                    Route::Normalize,
                    Route::Indexed,
                    Route::AlwaysAbove,
                ] {
                    let quality = stats(&scenes, input_mode, route, &index);
                    let repeat = (100000 / scenes.len()).max(1);
                    let mut alloc = Vec::new();
                    for mode in 0..3 {
                        let (calls, bytes) = allocations(|| {
                            black_box(execute(
                                mode,
                                &scenes,
                                &inputs,
                                input_mode,
                                route,
                                &index,
                                &mut buffer,
                                &mut output,
                                1,
                            ));
                        });
                        alloc.push(json!({"calls":calls,"bytes":bytes}));
                    }
                    let mut times: [Vec<f64>; 3] = Default::default();
                    let mut sums: [Option<u64>; 3] = [None; 3];
                    for round in 0..7 {
                        for offset in 0..3 {
                            let mode = (round + offset) % 3;
                            let start = Instant::now();
                            let sum = execute(
                                mode,
                                &scenes,
                                &inputs,
                                input_mode,
                                route,
                                &index,
                                &mut buffer,
                                &mut output,
                                repeat,
                            );
                            let ns = start.elapsed().as_secs_f64() * 1e9
                                / (scenes.len() * repeat) as f64;
                            if let Some(prev) = sums[mode] {
                                assert_eq!(prev, sum)
                            };
                            sums[mode] = Some(sum);
                            times[mode].push(ns);
                        }
                    }
                    assert_eq!(sums[1], sums[2]);
                    let correct = quality["correct"].as_u64().unwrap();
                    let measurements:Vec<_>=(0..3).map(|mode| { if mode==0 && route==Route::AlwaysAbove { return json!({"path":"adapter_only","available":false,"reason":"trivial baseline has no adapter"}); } let mut sorted=times[mode].clone(); sorted.sort_by(f64::total_cmp); let median=sorted[3]; json!({"path":(["adapter_only","scalar_end_to_end","batch_end_to_end"][mode]),"median_ns_per_attempt":median,"range_ns_per_attempt":[sorted[0],sorted[6]],"samples_ns_per_attempt":times[mode],"throughput_per_second":1e9/median,"ns_per_correct_decision":if correct==0 || mode==0 {None}else{Some(median*scenes.len() as f64/correct as f64)},"allocations":alloc[mode]}) }).collect();
                    paths
                        .push(json!({"route":route,"quality":quality,"measurements":measurements}));
                }
                reports.push(json!({"split":split,"radius_mode":radius,"input_mode":input_mode,"dataset_setup_ns":dataset_setup_ns,"dataset":dataset_stats(&scenes),"development_overlap":development_overlap(radius,input_mode),"collisions":collisions(&scenes,input_mode),"routes":paths}));
            }
        }
    }
    println!(
        "{}",
        json!({"dataset":m3::DATASET_REVISION,"source":m3::SOURCE_REVISION,"receiver":m3::RECEIVER_REVISION,"index_setup_ns":index_setup_ns,"index_storage_bytes":index.storage_bytes(),"samples":7,"measurement":"adapter-only excludes source and receiver; scalar and batch include source and receiver, exclude setup and JSON","energy_joules":null,"energy_reason":"no energy meter available","reports":reports})
    );
}
