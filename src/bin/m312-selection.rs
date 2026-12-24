//! Independent Rust recount; constructs only the permitted M3.1 selection role.
use ami::{
    m2::Decision,
    m3::{self, InputMode, RadiusMode},
    m31_data::{self, Role},
    m31_model::{Artifact, Wrapper},
    m301::{self, Transform},
};
use serde::Deserialize;
use std::io::{self, Read};
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Request {
    model: Artifact,
    calibration: [f64; 2],
    min: [f64; 2],
    max: [f64; 2],
    radius: RadiusMode,
    mode: InputMode,
    transform: Transform,
}
fn main() {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input).unwrap();
    let r: Request = serde_json::from_str(&input).unwrap();
    let bound = r.model.bind().unwrap();
    let index = m3::IndexedAdapter::default();
    let w = Wrapper {
        calibration_deg: r.calibration,
        training_norm_min: r.min,
        training_norm_max: r.max,
    };
    let mut counts = [[0usize; 8]; 2];
    let mut invalid = 0usize;
    for scene in m31_data::scenes(Role::Selection, r.radius) {
        let source = m3::source(&scene, r.mode);
        let candidate = m301::encode(&source, r.transform)
            .unwrap()
            .candidate()
            .values;
        if m3::adapt(&source, m3::Route::Normalize, &index).is_none() {
            invalid += 1;
        }
        let raw = w.run(&bound, candidate, &source, &index, false);
        let protected = w.run(&bound, candidate, &source, &index, true);
        if let Some(label) = scene.label_below_10_deg {
            let c = &mut counts[usize::from(label)];
            c[0] += 1;
            let slot = |x: Decision| match x {
                Decision::Below => 0,
                Decision::AtOrAbove => 1,
                Decision::Abstain => 2,
            };
            c[1 + slot(raw.decision)] += 1;
            c[4 + slot(protected.decision)] += 1;
            c[7] += usize::from(protected.fallback);
        }
    }
    println!(
        "{}",
        serde_json::json!({"negative":counts[0],"positive":counts[1],"invalid_source":invalid})
    );
}
