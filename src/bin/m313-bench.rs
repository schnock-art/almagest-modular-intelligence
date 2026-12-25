//! In-process, test-namespace-only end-to-end evaluation and interleaved timing.
use ami::{
    m2::Decision,
    m3::{self, InputMode, RadiusMode, SceneSpec},
    m31_model::{Artifact, Wrapper},
    m301::{self, Control, Transform},
};
use serde::Deserialize;
use std::{
    hint::black_box,
    io::{self, Read},
    time::Instant,
};
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct TestScene {
    scene: SceneSpec,
    truth: Option<bool>,
    stratum: Option<usize>,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Request {
    model_json: String,
    calibration: [f64; 2],
    min: [f64; 2],
    max: [f64; 2],
    mode: InputMode,
    transform: Transform,
    radius: RadiusMode,
    scenes: Vec<TestScene>,
}
fn main() {
    let mut text = String::new();
    io::stdin().read_to_string(&mut text).unwrap();
    let request: Request = serde_json::from_str(&text).unwrap();
    let loading = Instant::now();
    let artifact: Artifact = serde_json::from_str(&request.model_json).unwrap();
    let bound = artifact.bind().unwrap();
    let loading_ns = loading.elapsed().as_nanos();
    let wrapper = Wrapper {
        calibration_deg: request.calibration,
        training_norm_min: request.min,
        training_norm_max: request.max,
    };
    let prep = Instant::now();
    let index = m3::IndexedAdapter::default();
    let mut scenes = Vec::with_capacity(request.scenes.len());
    for test in request.scenes {
        assert!(
            test.scene.observation_id.starts_with("ami.m312.test.v1:")
                && (20_000_000..20_000_544).contains(&test.scene.group_id)
        );
        let scene = m3::scene_from_spec(test.scene).unwrap();
        scenes.push((scene, test.truth, test.stratum));
    }
    assert!(!scenes.is_empty());
    let setup_ns = prep.elapsed().as_nanos();
    let mut rows = Vec::with_capacity(scenes.len());
    for (scene, truth, stratum) in &scenes {
        let source = m3::source(scene, request.mode);
        let encoded = m301::encode(&source, request.transform).unwrap();
        let input = encoded.candidate().values;
        let raw = wrapper.run(&bound, input, &source, &index, false);
        let protected = wrapper.run(&bound, input, &source, &index, true);
        let target = m3::adapt(&source, m3::Route::Normalize, &index);
        let inverse = m301::evaluate(&source, &encoded, Control::KnownInverse, &index);
        let uncorrected = m301::evaluate(&source, &encoded, Control::Uncorrected, &index);
        rows.push(serde_json::json!({"group_id":scene.group_id,"variant":scene.variant,"stratum":stratum,"grid":scene.quantization_px,"resolution":scene.resolution_px,"noise":scene.noise_bound_per_axis_px,"truth":truth,"float_label":scene.label_below_10_deg,"source":source,"candidate":input,"model_output":bound.infer(input).ok(),"target_direction":target.map(|v|v.cos_sin),"inverse_features":inverse.normalized.map(|v|v.cos_sin),"uncorrected_features":uncorrected.normalized.map(|v|v.cos_sin),"raw":raw.decision,"protected":protected.decision,"fallback":protected.fallback,"normalization":m3::run(&source,m3::Route::Normalize,&index),"known_inverse":inverse.decision,"uncorrected":uncorrected.decision,"constant":m301::evaluate(&source,&encoded,Control::Constant,&index).decision}));
    }
    let mut times: [Vec<f64>; 6] = std::array::from_fn(|_| Vec::new());
    let names = [
        "raw",
        "protected",
        "normalization",
        "known_inverse",
        "constant",
        "uncorrected",
    ];
    let mut checksums = [0xcbf29ce484222325u64; 6];
    for row in &rows {
        for (route, name) in names.iter().enumerate() {
            let code = match row[*name].as_str().unwrap() {
                "below" => 1,
                "at_or_above" => 2,
                "abstain" => 3,
                _ => panic!("unexpected decision"),
            } + if route == 1 && row["fallback"] == true {
                4
            } else {
                0
            };
            checksums[route] = (checksums[route] ^ code).wrapping_mul(0x100000001b3);
        }
    }
    let mut rng = 0x7ac19e53u32;
    for _ in 0..31 {
        let mut order = [0, 1, 2, 3, 4, 5];
        for j in (1..6).rev() {
            rng ^= rng << 13;
            rng ^= rng >> 17;
            rng ^= rng << 5;
            order.swap(j, rng as usize % (j + 1));
        }
        for route in order {
            let start = Instant::now();
            let mut checksum = 0xcbf29ce484222325u64;
            for (scene, _, _) in &scenes {
                let source = m3::source(black_box(scene), request.mode);
                let (decision, fallback) = if route == 2 {
                    (m3::run(&source, m3::Route::Normalize, &index), false)
                } else {
                    let encoded = m301::encode(&source, request.transform).unwrap();
                    let input = encoded.candidate().values;
                    match route {
                        0 => {
                            let v = wrapper.run(&bound, input, &source, &index, false);
                            (v.decision, v.fallback)
                        }
                        1 => {
                            let v = wrapper.run(&bound, input, &source, &index, true);
                            (v.decision, v.fallback)
                        }
                        3 => (
                            m301::evaluate(&source, &encoded, Control::KnownInverse, &index)
                                .decision,
                            false,
                        ),
                        4 => (
                            m301::evaluate(&source, &encoded, Control::Constant, &index).decision,
                            false,
                        ),
                        _ => (
                            m301::evaluate(&source, &encoded, Control::Uncorrected, &index)
                                .decision,
                            false,
                        ),
                    }
                };
                let code = match black_box(decision) {
                    Decision::Below => 1,
                    Decision::AtOrAbove => 2,
                    Decision::Abstain => 3,
                } + u64::from(black_box(fallback)) * 4;
                checksum = (checksum ^ code).wrapping_mul(0x100000001b3);
            }
            times[route].push(start.elapsed().as_nanos() as f64 / scenes.len() as f64);
            assert_eq!(checksum, checksums[route], "measured batch mismatch");
        }
    }
    let stats: Vec<_> = times
        .iter_mut()
        .map(|v| {
            v.sort_by(f64::total_cmp);
            serde_json::json!({"median_ns":v[15],"min_ns":v[0],"max_ns":v[30],"samples_ns":v})
        })
        .collect();
    println!(
        "{}",
        serde_json::json!({"schema":"ami.m313.test-evaluation.v1","mode":request.mode,"radius":request.radius,"model_loading_ns":loading_ns,"preparation_ns":setup_ns,"samples":31,"order":"seeded xorshift Fisher-Yates","batch_checksum_overhead_included":true,"checksums":checksums,"timing":{"raw":stats[0],"protected":stats[1],"normalization":stats[2],"known_inverse":stats[3],"constant":stats[4],"uncorrected":stats[5]},"rows":rows})
    );
}
