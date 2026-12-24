//! Interleaved development-selection-only wrapper comparison.
use ami::{
    m2::Decision,
    m3::{self, InputMode, RadiusMode},
    m31_data::{self, Role},
    m31_model::{Artifact, Wrapper},
    m301::{self, Transform},
    m311,
};
use serde_json::{Value, json};
use std::{hint::black_box, time::Instant};
fn pair(v: &Value) -> [f64; 2] {
    [v[0].as_f64().unwrap(), v[1].as_f64().unwrap()]
}
fn med(v: &mut [f64]) -> f64 {
    v.sort_by(f64::total_cmp);
    v[v.len() / 2]
}
fn phase<F: FnMut()>(count: usize, mut work: F) -> f64 {
    let mut samples = Vec::with_capacity(31);
    for _ in 0..31 {
        let start = Instant::now();
        for _ in 0..10 {
            work();
        }
        samples.push(start.elapsed().as_nanos() as f64 / (10 * count) as f64);
    }
    med(&mut samples)
}
fn main() {
    let doc: Value = serde_json::from_slice(
        &std::fs::read("archives/m31-2026-12-25/target-m31/development-results.json").unwrap(),
    )
    .unwrap();
    let records = doc["results"].as_array().unwrap();
    let mut result = Vec::new();
    for selection in doc["selected"].as_array().unwrap() {
        let artifact_name = selection["artifact"].as_str().unwrap();
        let record = records
            .iter()
            .find(|r| r["artifact"] == artifact_name)
            .unwrap();
        let start = Instant::now();
        let filename = artifact_name.rsplit(['\\', '/']).next().unwrap();
        let artifact: Artifact = serde_json::from_slice(
            &std::fs::read(format!("archives/m31-2026-12-25/target-m31/{filename}")).unwrap(),
        )
        .unwrap();
        let bind = artifact.bind().unwrap();
        let loading_ns = start.elapsed().as_nanos();
        let w = Wrapper {
            calibration_deg: pair(&record["calibration_max_per_pointer_deg"]),
            training_norm_min: pair(&record["training_norm_min"]),
            training_norm_max: pair(&record["training_norm_max"]),
        };
        let parts: Vec<_> = selection["condition"]
            .as_str()
            .unwrap()
            .split("__")
            .collect();
        let tr = match parts[0] {
            "identity" => Transform::Identity,
            "independent_rotations" => Transform::IndependentRotations,
            "linear_mix" => Transform::LinearMix,
            "nonlinear_shear" => Transform::NonlinearShear,
            _ => panic!(),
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
        let setup = Instant::now();
        let scenes = m31_data::scenes(Role::Selection, radius);
        let index = m3::IndexedAdapter::default();
        let setup_ns = setup.elapsed().as_nanos();
        for s in &scenes {
            let source = m3::source(s, mode);
            let input = m301::encode(&source, tr).unwrap().candidate().values;
            for protected in [false, true] {
                let original = w.run(&bind, input, &source, &index, protected);
                let a = m311::run(&w, &bind, input, &source, &index, protected, true);
                let b = m311::run(&w, &bind, input, &source, &index, protected, false);
                assert_eq!(
                    (original.decision, original.fallback),
                    (a.outcome.decision, a.outcome.fallback)
                );
                assert_eq!(
                    (original.decision, original.fallback),
                    (b.outcome.decision, b.outcome.fallback)
                );
                match (a.features, b.features) {
                    (Some(x), Some(y)) => {
                        assert_eq!(x.cos_sin, y.cos_sin);
                        assert_eq!(x.angle_uncertainty_deg, y.angle_uncertainty_deg);
                    }
                    (None, None) => (),
                    _ => panic!("trace mismatch"),
                }
            }
        }
        let prepared: Vec<_> = scenes
            .iter()
            .filter_map(|s| {
                let source = m3::source(s, mode);
                let features = m3::adapt(&source, m3::Route::Normalize, &index)?;
                let input = m301::encode(&source, tr).ok()?.candidate().values;
                let output = bind.infer(input).ok()?;
                let norm = source.xy_px.map(|p| p[0].hypot(p[1]));
                Some((source, input, output, norm, features))
            })
            .collect();
        assert!(!prepared.is_empty());
        let n = prepared.len();
        let validity = phase(n, || {
            for (s, _, _, _, _) in &prepared {
                for i in 0..2 {
                    let [x, y] = black_box(s.xy_px[i]);
                    let e = black_box(s.error_radius_px[i]);
                    let norm = x.hypot(y);
                    black_box(
                        x.is_finite()
                            && y.is_finite()
                            && e.is_finite()
                            && e >= 0.0
                            && norm.is_finite()
                            && norm >= m3::MIN_NORM_PX
                            && e < norm,
                    );
                }
            }
        });
        let uncertainty = phase(n, || {
            for (s, _, _, norm, _) in &prepared {
                for i in 0..2 {
                    black_box(
                        (black_box(s.error_radius_px[i]) / black_box(norm[i]))
                            .asin()
                            .to_degrees()
                            + 1e-9,
                    );
                }
            }
        });
        let domain = phase(n, || {
            for (_, _, _, norm, _) in &prepared {
                black_box((0..2).any(|i| {
                    black_box(norm[i]) < w.training_norm_min[i]
                        || black_box(norm[i]) > w.training_norm_max[i]
                }));
            }
        });
        let inference = phase(n, || {
            for (_, input, _, _, _) in &prepared {
                let _ = black_box(bind.infer(black_box(*input)));
            }
        });
        let output_norm = phase(n, || {
            for (_, _, out, _, _) in &prepared {
                for i in 0..2 {
                    let x = black_box(out[2 * i]);
                    let y = black_box(out[2 * i + 1]);
                    let norm = x.hypot(y);
                    black_box([x / norm, y / norm]);
                }
            }
        });
        let fallback = phase(n, || {
            for (source, _, _, _, _) in &prepared {
                black_box(m3::adapt(black_box(source), m3::Route::Normalize, &index));
            }
        });
        let receiver = phase(n, || {
            for (_, _, _, _, features) in &prepared {
                black_box(m3::receiver(black_box(features)));
            }
        });
        let components = json!({"valid_observations":n,"source_validity_ns":validity,"source_uncertainty_ns":uncertainty,"domain_guard_ns":domain,"model_inference_ns":inference,"output_normalization_ns":output_norm,"forced_fallback_normalization_ns":fallback,"receiver_ns":receiver});
        let slices = [
            "all_labelled",
            "positive",
            "negative",
            "near",
            "away",
            "wraparound",
            "source_valid",
            "source_invalid",
            "resolution_128",
            "resolution_256",
            "noisy",
            "noise_free",
            "quantization_0.5",
            "quantization_1",
            "quantization_2",
        ];
        let mut per = Vec::new();
        for slice in slices {
            if mode == InputMode::Continuous && slice.starts_with("quantization_") {
                continue;
            }
            let filtered: Vec<_> = scenes
                .iter()
                .filter(|s| {
                    let labelled = s.label_below_10_deg.is_some();
                    let src = m3::source(s, mode);
                    let valid = m3::adapt(&src, m3::Route::Normalize, &index).is_some();
                    let delta = (s.angle_rad[0] - s.angle_rad[1]).abs();
                    let sep = delta.min(std::f64::consts::TAU - delta).to_degrees();
                    match slice {
                        "all_labelled" => labelled,
                        "positive" => s.label_below_10_deg == Some(true),
                        "negative" => s.label_below_10_deg == Some(false),
                        "near" => labelled && (sep - 10.0).abs() <= 0.1,
                        "away" => labelled && (sep - 10.0).abs() > 0.1,
                        "wraparound" => {
                            labelled
                                && s.angle_rad[0].min(s.angle_rad[1]).to_degrees() < 10.0
                                && s.angle_rad[0].max(s.angle_rad[1]).to_degrees() >= 350.0
                        }
                        "source_valid" => labelled && valid,
                        "source_invalid" => !valid,
                        "resolution_128" => labelled && s.resolution_px == 128,
                        "resolution_256" => labelled && s.resolution_px == 256,
                        "noisy" => labelled && s.noise_bound_per_axis_px > 0.0,
                        "noise_free" => labelled && s.noise_bound_per_axis_px == 0.0,
                        "quantization_0.5" => labelled && s.quantization_px == 0.5,
                        "quantization_1" => labelled && s.quantization_px == 1.0,
                        "quantization_2" => labelled && s.quantization_px == 2.0,
                        _ => false,
                    }
                })
                .collect();
            let groups: std::collections::HashSet<_> =
                filtered.iter().map(|s| s.group_id).collect();
            let eligible = filtered.len() >= 5 && groups.len() >= 5;
            if !eligible {
                per.push(json!({"slice":slice,"attempts":filtered.len(),"groups":groups.len(),"eligible":false}));
                continue;
            }
            let mut times = [Vec::new(), Vec::new()];
            let mut rng = 0xabc98388u32;
            for _ in 0..31 {
                rng ^= rng << 13;
                rng ^= rng >> 17;
                rng ^= rng << 5;
                let order = if rng & 1 == 0 { [0, 1] } else { [1, 0] };
                for route in order {
                    let start = Instant::now();
                    for _ in 0..10 {
                        for s in &filtered {
                            let source = m3::source(black_box(s), mode);
                            let input = m301::encode(&source, tr).unwrap().candidate().values;
                            let out = if route == 0 {
                                w.run(&bind, input, &source, &index, true)
                            } else {
                                m311::run(&w, &bind, input, &source, &index, true, false).outcome
                            };
                            black_box((out.decision, out.fallback));
                        }
                    }
                    times[route]
                        .push(start.elapsed().as_nanos() as f64 / (10 * filtered.len()) as f64);
                }
            }
            let mut correct = 0usize;
            let mut abstain = 0usize;
            let mut fallback = 0usize;
            for s in &filtered {
                let source = m3::source(s, mode);
                let input = m301::encode(&source, tr).unwrap().candidate().values;
                let out = w.run(&bind, input, &source, &index, true);
                fallback += usize::from(out.fallback);
                if out.decision == Decision::Abstain {
                    abstain += 1;
                }
                if let Some(label) = s.label_below_10_deg
                    && ((out.decision == Decision::Below && label)
                        || (out.decision == Decision::AtOrAbove && !label))
                {
                    correct += 1;
                }
            }
            let ref_ns = med(&mut times[0]);
            let opt_ns = med(&mut times[1]);
            per.push(json!({"slice":slice,"attempts":filtered.len(),"groups":groups.len(),"eligible":true,"reference_ns":ref_ns,"optimized_ns":opt_ns,"reference_min_ns":times[0][0],"reference_max_ns":times[0][30],"optimized_min_ns":times[1][0],"optimized_max_ns":times[1][30],"correct":correct,"abstain":abstain,"fallback":fallback,"reference_ns_per_correct":if correct>0{Some(ref_ns*filtered.len() as f64/correct as f64)}else{None},"optimized_ns_per_correct":if correct>0{Some(opt_ns*filtered.len() as f64/correct as f64)}else{None}}));
        }
        result.push(json!({"condition":selection["condition"],"artifact":artifact_name,"loading_ns":loading_ns,"setup_ns":setup_ns,"checked_observations":scenes.len(),"checked_modes":2,"component_microbenchmarks":components,"slices":per}));
    }
    println!(
        "{}",
        json!({"schema":"ami.m311.benchmark.v1","repetitions":31,"rounds_per_sample":10,"order":"deterministic xorshift interleaving","results":result})
    );
}
