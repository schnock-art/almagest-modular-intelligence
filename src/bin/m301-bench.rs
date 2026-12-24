//! M3.0.1 controls measured only on M3.0 development training groups.
use ami::{
    m2::Decision,
    m3::{self, IndexedAdapter, InputMode, Observation, RadiusMode, Route, Scene, Split},
    m301::{self, Control, Encoded, Outcome, Transform},
};
use serde_json::{Value, json};
use std::{
    alloc::{GlobalAlloc, Layout, System},
    hint::black_box,
    sync::atomic::{AtomicBool, AtomicU64, Ordering},
    time::Instant,
};

struct Counting;
static ACTIVE: AtomicBool = AtomicBool::new(false);
static CALLS: AtomicU64 = AtomicU64::new(0);
static BYTES: AtomicU64 = AtomicU64::new(0);
unsafe impl GlobalAlloc for Counting {
    unsafe fn alloc(&self, l: Layout) -> *mut u8 {
        let p = unsafe { System.alloc(l) };
        if !p.is_null() && ACTIVE.load(Ordering::Relaxed) {
            CALLS.fetch_add(1, Ordering::Relaxed);
            BYTES.fetch_add(l.size() as u64, Ordering::Relaxed);
        }
        p
    }
    unsafe fn dealloc(&self, p: *mut u8, l: Layout) {
        unsafe { System.dealloc(p, l) }
    }
    unsafe fn realloc(&self, p: *mut u8, l: Layout, n: usize) -> *mut u8 {
        let q = unsafe { System.realloc(p, l, n) };
        if !q.is_null() && ACTIVE.load(Ordering::Relaxed) {
            CALLS.fetch_add(1, Ordering::Relaxed);
            BYTES.fetch_add(n as u64, Ordering::Relaxed);
        }
        q
    }
}
#[global_allocator]
static ALLOC: Counting = Counting;
fn count(f: impl FnOnce()) -> (u64, u64) {
    CALLS.store(0, Ordering::Relaxed);
    BYTES.store(0, Ordering::Relaxed);
    ACTIVE.store(true, Ordering::SeqCst);
    f();
    ACTIVE.store(false, Ordering::SeqCst);
    (CALLS.load(Ordering::Relaxed), BYTES.load(Ordering::Relaxed))
}
fn consume(
    raw: Option<[[f64; 2]; 2]>,
    features: Option<m3::ReceiverInput>,
    decision: Option<Decision>,
) -> u64 {
    let mut n = 0u64;
    if let Some(raw) = black_box(raw) {
        for value in raw.into_iter().flatten() {
            n = n.wrapping_add(black_box(value.to_bits()));
        }
    }
    if let Some(features) = black_box(features) {
        for value in features
            .cos_sin
            .into_iter()
            .flatten()
            .chain(features.angle_uncertainty_deg)
        {
            n = n.wrapping_add(black_box(value.to_bits()));
        }
    }
    if let Some(decision) = black_box(decision) {
        n = n.wrapping_add(black_box(decision as u64));
    }
    black_box(n)
}
fn quality(
    scenes: &[Scene],
    source: &[Observation],
    encoded: &[Encoded],
    control: Control,
    index: &IndexedAdapter,
) -> Value {
    let (mut labelled, mut correct, mut wrong, mut abstain, mut undefined_decisions) =
        (0, 0, 0, 0, 0);
    let (mut hard_compared, mut hard_disagreement, mut components) = (0, 0, 0);
    let (mut pre_sq, mut post_sq, mut pre_max, mut post_max, mut angle_sum, mut angle_max) =
        (0.0_f64, 0.0_f64, 0.0_f64, 0.0_f64, 0.0_f64, 0.0_f64);
    for ((scene, source), encoded) in scenes.iter().zip(source).zip(encoded) {
        let outcome = m301::evaluate(source, encoded, control, index);
        match scene.label_below_10_deg {
            Some(label) => {
                labelled += 1;
                if outcome.decision == Decision::Abstain {
                    abstain += 1;
                } else if (outcome.decision == Decision::Below) == label {
                    correct += 1;
                } else {
                    wrong += 1;
                }
            }
            None => {
                if outcome.decision != Decision::Abstain {
                    undefined_decisions += 1;
                }
            }
        }
        let teacher = m3::adapt(source, Route::Normalize, index);
        if let (Some(teacher), Some(pred), Some(raw)) =
            (teacher, outcome.normalized, outcome.raw_features)
        {
            for p in 0..2 {
                for k in 0..2 {
                    let before = (raw[p][k] - teacher.cos_sin[p][k]).abs();
                    let after = (pred.cos_sin[p][k] - teacher.cos_sin[p][k]).abs();
                    pre_sq += before * before;
                    post_sq += after * after;
                    pre_max = pre_max.max(before);
                    post_max = post_max.max(after);
                    components += 1;
                }
                let [c1, s1] = teacher.cos_sin[p];
                let [c2, s2] = pred.cos_sin[p];
                let error = (s1 * c2 - c1 * s2)
                    .abs()
                    .atan2(c1 * c2 + s1 * s2)
                    .to_degrees();
                angle_sum += error;
                angle_max = angle_max.max(error);
            }
            let mut a = teacher;
            let mut b = pred;
            a.angle_uncertainty_deg = [0.0; 2];
            b.angle_uncertainty_deg = [0.0; 2];
            if let (Some(x), Some(y)) = (m3::receiver(&a), m3::receiver(&b))
                && x != Decision::Abstain
                && y != Decision::Abstain
            {
                hard_compared += 1;
                if x != y {
                    hard_disagreement += 1;
                }
            }
        }
    }
    let decided = correct + wrong;
    json!({"attempts":scenes.len(),"labelled":labelled,"correct":correct,"incorrect":wrong,"abstain":abstain,"undefined_decisions":undefined_decisions,"coverage":if labelled==0 {None}else{Some(decided as f64/labelled as f64)},"accuracy_when_decided":if decided==0 {None}else{Some(correct as f64/decided as f64)},"feature_components":components,"pre_normalization_mse":if components==0 {None}else{Some(pre_sq/components as f64)},"post_normalization_mse":if components==0 {None}else{Some(post_sq/components as f64)},"pre_normalization_max_abs":if components==0 {None}else{Some(pre_max)},"post_normalization_max_abs":if components==0 {None}else{Some(post_max)},"post_normalization_mean_angle_deg":if components==0 {None}else{Some(angle_sum/(components/2) as f64)},"post_normalization_max_angle_deg":if components==0 {None}else{Some(angle_max)},"hard_decision_compared":hard_compared,"hard_decision_disagreements":hard_disagreement})
}
#[allow(clippy::too_many_arguments)]
fn run(
    mode: usize,
    scenes: &[Scene],
    input_mode: InputMode,
    transform: Transform,
    control: Control,
    index: &IndexedAdapter,
    source: &mut [Observation],
    encoded: &mut [Encoded],
    out: &mut [Outcome],
    repeat: usize,
) -> u64 {
    let mut sum = 0u64;
    for _ in 0..repeat {
        match mode {
            0 => {
                for (source, encoded) in source.iter().zip(encoded.iter()) {
                    let (raw, features) =
                        m301::adapt_control(black_box(source), black_box(encoded), control, index);
                    sum = sum.wrapping_add(consume(raw, features, None));
                }
            }
            1 => {
                for scene in scenes {
                    let source = m3::source(black_box(scene), input_mode);
                    let encoded = black_box(m301::encode(&source, transform).unwrap());
                    let r = m301::evaluate(&source, &encoded, control, index);
                    sum = sum.wrapping_add(consume(r.raw_features, r.normalized, Some(r.decision)));
                }
            }
            _ => {
                for ((scene, s), e) in scenes.iter().zip(source.iter_mut()).zip(encoded.iter_mut())
                {
                    *s = m3::source(black_box(scene), input_mode);
                    *e = black_box(m301::encode(s, transform).unwrap());
                }
                m301::evaluate_batch(source, encoded, control, index, out).unwrap();
                for r in out.iter() {
                    sum = sum.wrapping_add(consume(r.raw_features, r.normalized, Some(r.decision)));
                }
            }
        }
    }
    black_box(sum)
}
fn main() {
    let index = IndexedAdapter::default();
    let mut reports = Vec::new();
    for radius in [RadiusMode::Fixed, RadiusMode::Variable] {
        let scenes = m3::generate_development(Split::Train, radius).unwrap();
        for input_mode in [InputMode::Continuous, InputMode::Quantized] {
            for transform in [
                Transform::Identity,
                Transform::IndependentRotations,
                Transform::LinearMix,
                Transform::NonlinearShear,
            ] {
                let mut source: Vec<_> = scenes.iter().map(|s| m3::source(s, input_mode)).collect();
                let mut encoded: Vec<_> = source
                    .iter()
                    .map(|s| m301::encode(s, transform).unwrap())
                    .collect();
                let initial = m301::evaluate(&source[0], &encoded[0], Control::Constant, &index);
                let mut out = vec![initial; source.len()];
                let mut controls = Vec::new();
                for control in [
                    Control::IdentityPassthrough,
                    Control::SourceNormalization,
                    Control::Uncorrected,
                    Control::KnownInverse,
                    Control::IndexedInverse,
                    Control::Constant,
                ] {
                    let metrics = quality(&scenes, &source, &encoded, control, &index);
                    let repeat = (30000 / scenes.len()).max(1);
                    let mut allocation = Vec::new();
                    for mode in 0..3 {
                        let (calls, bytes) = count(|| {
                            black_box(run(
                                mode,
                                &scenes,
                                input_mode,
                                transform,
                                control,
                                &index,
                                &mut source,
                                &mut encoded,
                                &mut out,
                                1,
                            ));
                        });
                        allocation.push(json!({"calls":calls,"bytes":bytes}));
                    }
                    let mut samples: [Vec<f64>; 3] = Default::default();
                    let mut sums: [Option<u64>; 3] = [None; 3];
                    for round in 0..5 {
                        for offset in 0..3 {
                            let mode = (round + offset) % 3;
                            let start = Instant::now();
                            let checksum = run(
                                mode,
                                &scenes,
                                input_mode,
                                transform,
                                control,
                                &index,
                                &mut source,
                                &mut encoded,
                                &mut out,
                                repeat,
                            );
                            let ns = start.elapsed().as_secs_f64() * 1e9
                                / (scenes.len() * repeat) as f64;
                            if let Some(prev) = sums[mode] {
                                assert_eq!(prev, checksum)
                            }
                            sums[mode] = Some(checksum);
                            samples[mode].push(ns);
                        }
                    }
                    assert_eq!(sums[1], sums[2]);
                    let correct = metrics["correct"].as_u64().unwrap();
                    let paths:Vec<_>=(0..3).map(|i|{if i==0&&control==Control::Constant{return json!({"path":"adapter_only","available":false});}let mut sorted=samples[i].clone();sorted.sort_by(f64::total_cmp);let median=sorted[2];json!({"path":(["adapter_only","scalar_end_to_end","batch_end_to_end"][i]),"median_ns_per_attempt":median,"range_ns_per_attempt":[sorted[0],sorted[4]],"samples_ns_per_attempt":samples[i],"throughput_per_second":1e9/median,"ns_per_correct_decision":if correct==0||i==0{None}else{Some(median*scenes.len() as f64/correct as f64)},"checksum":sums[i],"allocations":allocation[i]})}).collect();
                    controls.push(json!({"control":control,"quality":metrics,"paths":paths}));
                }
                reports.push(json!({"radius_mode":radius,"input_mode":input_mode,"transform":transform,"controls":controls}));
            }
        }
    }
    println!(
        "{}",
        json!({"dataset":m3::DATASET_REVISION,"representation":m301::REPRESENTATION_REVISION,"split":"train_only","samples":5,"measurement":"all raw and normalized features and uncertainty consumed; end-to-end includes source and representation transform","index_storage_bytes":index.storage_bytes(),"energy_joules":null,"energy_reason":"no meter","reports":reports})
    );
}
