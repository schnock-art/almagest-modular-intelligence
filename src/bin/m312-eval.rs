//! Test-namespace-only bridge to the frozen M3 endpoints; no data generation.
use ami::{
    m3::{self, InputMode, SceneSpec},
    m31_model::{Artifact, Wrapper},
    m301::{self, Control, Transform},
};
use serde::Deserialize;
use std::io::{self, BufRead, Write};
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Request {
    scene: SceneSpec,
    mode: InputMode,
    transform: Transform,
    model: Artifact,
    calibration: [f64; 2],
    min: [f64; 2],
    max: [f64; 2],
}
fn main() {
    let mut stdout = io::BufWriter::new(io::stdout().lock());
    for line in io::stdin().lock().lines() {
        let result = (|| -> Result<serde_json::Value, String> {
            let request: Request = serde_json::from_str(&line.map_err(|e| e.to_string())?)
                .map_err(|e| e.to_string())?;
            if !request
                .scene
                .observation_id
                .starts_with("ami.m312.test.v1:")
                || !(20_000_000..20_000_544).contains(&request.scene.group_id)
            {
                return Err("production and foreign namespaces are sealed".into());
            }
            let scene = m3::scene_from_spec(request.scene).map_err(|e| format!("{e:?}"))?;
            let source = m3::source(&scene, request.mode);
            let encoded = m301::encode(&source, request.transform).map_err(|e| format!("{e:?}"))?;
            let model = request.model.bind().map_err(|e| format!("{e:?}"))?;
            let wrapper = Wrapper {
                calibration_deg: request.calibration,
                training_norm_min: request.min,
                training_norm_max: request.max,
            };
            let index = m3::IndexedAdapter::default();
            let input = encoded.candidate().values;
            let output = model.infer(input).ok();
            let target = m3::adapt(&source, m3::Route::Normalize, &index);
            let raw = wrapper.run(&model, input, &source, &index, false);
            let protected = wrapper.run(&model, input, &source, &index, true);
            Ok(
                serde_json::json!({"source":source,"candidate":input,"model_output":output,"target_direction":target.map(|v|v.cos_sin),"raw":raw.decision,"protected":protected.decision,"fallback":protected.fallback,"normalization":m3::run(&source,m3::Route::Normalize,&index),"known_inverse":m301::evaluate(&source,&encoded,Control::KnownInverse,&index).decision,"uncorrected":m301::evaluate(&source,&encoded,Control::Uncorrected,&index).decision,"float_label":scene.label_below_10_deg}),
            )
        })();
        let value = match result {
            Ok(value) => value,
            Err(error) => serde_json::json!({"error":error}),
        };
        writeln!(stdout, "{value}").unwrap();
        stdout.flush().unwrap();
    }
}
