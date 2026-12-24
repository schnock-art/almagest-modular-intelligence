//! Frozen M3.0 synthetic source, directional receiver, and untrained baselines.
use crate::m2::{Decision, classify};
use serde::{Deserialize, Serialize};
use std::f64::consts::{PI, TAU};

pub const DATASET_REVISION: &str = "m3.geometry.dataset.v1";
pub const SOURCE_REVISION: &str = "m3.relative_cartesian_source.v1";
pub const RECEIVER_REVISION: &str = "m3.sincos_threshold_receiver.v1";
pub const MIN_NORM_PX: f64 = 1e-9;
pub const INDEX_BINS: usize = 4096;
const FP_ALLOWANCE_DEG: f64 = 1e-9;

pub fn contracts() -> serde_json::Value {
    serde_json::json!({
        "dataset": DATASET_REVISION,
        "source":{"revision":SOURCE_REVISION,"input":"synthetic_scene_geometry.v1","output":"ordered_relative_cartesian_xy_with_error_ball.v1","precision":"f64","frame":"pixel_xy_y_up_relative_to_exact_origin","identity":"scene_id retained out of model input","rounding":"absolute pixel grid, ties away from zero"},
        "receiver":{"revision":RECEIVER_REVISION,"input":"ordered_unit_cos_sin_pair_with_angle_uncertainty.v1","output":"strict_separation_below_10_degrees_or_abstain.v1","precision":"f64","hidden_ground_truth_access":false},
        "minimum_observed_norm_px":MIN_NORM_PX,"index_bins":INDEX_BINS,"floating_point_allowance_degrees":FP_ALLOWANCE_DEG,
        "reserved":{"held_out_groups":"group % 10 == 8","shift_groups":"group % 10 == 9","access":"blocked until candidate selection"}
    })
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Split {
    Train,
    Validation,
    HeldOut,
    Shift,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum RadiusMode {
    Fixed,
    Variable,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum InputMode {
    Continuous,
    Quantized,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Error {
    ReservedSplit,
    InvalidInput,
    OutputLength,
}

/// Absolute positions and angles are ground truth, never receiver inputs.
#[derive(Clone, Debug, Serialize)]
pub struct Scene {
    pub dataset_revision: &'static str,
    pub group_id: u32,
    pub variant: u8,
    pub observation_id: String,
    pub resolution_px: u16,
    pub origin_px: [f64; 2],
    pub angle_rad: [f64; 2],
    pub radius_px: [f64; 2],
    pub noise_px: [[f64; 2]; 2],
    pub noise_bound_per_axis_px: f64,
    pub quantization_px: f64,
    pub label_below_10_deg: Option<bool>,
}
/// Explicit parameters for independent, local diagnostics. Labels are recomputed.
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct SceneSpec {
    pub group_id: u32,
    pub variant: u8,
    pub observation_id: String,
    pub resolution_px: u16,
    pub origin_px: [f64; 2],
    pub angle_rad: [f64; 2],
    pub radius_px: [f64; 2],
    pub noise_px: [[f64; 2]; 2],
    pub noise_bound_per_axis_px: f64,
    pub quantization_px: f64,
}
pub fn scene_from_spec(s: SceneSpec) -> Result<Scene, Error> {
    if s.observation_id.is_empty()
        || s.resolution_px < 2
        || !s.quantization_px.is_finite()
        || s.quantization_px <= 0.0
        || s.quantization_px > s.resolution_px as f64
        || !s.noise_bound_per_axis_px.is_finite()
        || s.noise_bound_per_axis_px < 0.0
    {
        return Err(Error::InvalidInput);
    }
    if s.origin_px
        .iter()
        .any(|v| !v.is_finite() || *v < 0.0 || *v >= s.resolution_px as f64)
        || s.angle_rad
            .iter()
            .any(|v| !v.is_finite() || !(0.0..TAU).contains(v))
        || s.radius_px.iter().any(|v| !v.is_finite() || *v < 0.0)
        || s.noise_px
            .iter()
            .flatten()
            .any(|v| !v.is_finite() || v.abs() > s.noise_bound_per_axis_px)
    {
        return Err(Error::InvalidInput);
    }
    for i in 0..2 {
        let x = s.origin_px[0] + s.radius_px[i] * s.angle_rad[i].cos() + s.noise_px[i][0];
        let y = s.origin_px[1] - s.radius_px[i] * s.angle_rad[i].sin() - s.noise_px[i][1];
        if !x.is_finite()
            || !y.is_finite()
            || !(0.0..s.resolution_px as f64).contains(&x)
            || !(0.0..s.resolution_px as f64).contains(&y)
        {
            return Err(Error::InvalidInput);
        }
    }
    let label_below_10_deg = label(s.angle_rad, s.radius_px);
    Ok(Scene {
        dataset_revision: DATASET_REVISION,
        group_id: s.group_id,
        variant: s.variant,
        observation_id: s.observation_id,
        resolution_px: s.resolution_px,
        origin_px: s.origin_px,
        angle_rad: s.angle_rad,
        radius_px: s.radius_px,
        noise_px: s.noise_px,
        noise_bound_per_axis_px: s.noise_bound_per_axis_px,
        quantization_px: s.quantization_px,
        label_below_10_deg,
    })
}
/// The only adapter input: ordered A/B origin-relative XY, with a per-pointer
/// Euclidean source-error bound. Identity is deliberately outside model inputs.
#[derive(Clone, Copy, Debug, Serialize)]
pub struct Observation {
    pub xy_px: [[f64; 2]; 2],
    pub error_radius_px: [f64; 2],
}
/// The receiver sees only ordered [cos,sin] features and uncertainty.
#[derive(Clone, Copy, Debug, Serialize)]
pub struct ReceiverInput {
    pub cos_sin: [[f64; 2]; 2],
    pub angle_uncertainty_deg: [f64; 2],
}

fn random(group: u32, stream: u64) -> f64 {
    let mut z = (group as u64)
        .wrapping_mul(0x9e3779b97f4a7c15)
        .wrapping_add(stream.wrapping_mul(0xd1b54a32d192ed03))
        .wrapping_add(0x6a09e667f3bcc909);
    z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
    z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
    z ^= z >> 31;
    ((z >> 11) as f64) * (1.0 / ((1u64 << 53) as f64))
}
fn label(angles: [f64; 2], radii: [f64; 2]) -> Option<bool> {
    if radii.contains(&0.0) {
        return None;
    }
    let d = (angles[0] - angles[1]).abs().rem_euclid(TAU);
    Some(d.min(TAU - d) < PI / 18.0)
}
fn make_scene(group: u32, variant: u8, mode: RadiusMode, shift: bool) -> Scene {
    let resolution_px = if shift {
        if random(group, 1) < 0.5 { 512 } else { 1024 }
    } else if random(group, 1) < 0.5 {
        128
    } else {
        256
    };
    let mut origin_px = [
        resolution_px as f64 * (0.42 + 0.16 * random(group, 2)),
        resolution_px as f64 * (0.42 + 0.16 * random(group, 3)),
    ];
    let mut a = TAU * random(group, 4);
    let positive = random(group, 8) < 0.5;
    // Independent phase proposals with bounded rejection for balanced interior/far slices.
    // Boundary variants below are deliberately paired.
    let mut b = if positive {
        (a + 4.5_f64.to_radians()).rem_euclid(TAU)
    } else {
        (a + PI).rem_euclid(TAU)
    };
    for trial in 0..512u64 {
        let candidate = TAU * random(group, 1000 + trial);
        let d = (a - candidate).abs();
        let degrees = d.min(TAU - d).to_degrees();
        if (positive && degrees < 9.0) || (!positive && degrees > 11.0) {
            b = candidate;
            break;
        }
    }
    let mut radii = match (mode, shift) {
        (RadiusMode::Fixed, true) => [96.0, 96.0],
        (RadiusMode::Variable, true) => [
            96.0 + 96.0 * random(group, 6),
            96.0 + 96.0 * random(group, 7),
        ],
        (RadiusMode::Fixed, false) => [32.0, 32.0],
        (RadiusMode::Variable, false) => {
            [4.0 + 40.0 * random(group, 6), 4.0 + 40.0 * random(group, 7)]
        }
    };
    // Related boundary variants share a base scene and remain in one split.
    if variant == 1 {
        b = (a + 9.95_f64.to_radians()).rem_euclid(TAU);
    }
    if variant == 2 {
        b = (a + 10.05_f64.to_radians()).rem_euclid(TAU);
    }
    // Development collision with identical rounded coordinates, opposite labels.
    if group == 0 && (variant == 1 || variant == 2) {
        a = 0.0;
        b = if variant == 1 {
            9.95_f64.to_radians()
        } else {
            10.05_f64.to_radians()
        };
        radii = [32.0, 32.0];
        origin_px = [64.0, 64.0];
    }
    if variant == 3 && group.is_multiple_of(7) {
        radii[1] = if group.is_multiple_of(14) { 0.0 } else { 1e-12 };
    }
    let noise_bound = if variant == 0 {
        if shift { 0.5 } else { 0.125 }
    } else {
        0.0
    };
    let noise_px = std::array::from_fn(|p| {
        std::array::from_fn(|axis| {
            (2.0 * random(group, 10 + (variant as u64) * 8 + (p * 2 + axis) as u64) - 1.0)
                * noise_bound
        })
    });
    let quantization_px = if shift {
        if random(group, 20) < 0.5 { 4.0 } else { 8.0 }
    } else if group == 0 {
        1.0
    } else {
        [0.5, 1.0, 2.0][(random(group, 20) * 3.0) as usize]
    };
    Scene {
        dataset_revision: DATASET_REVISION,
        group_id: group,
        variant,
        observation_id: format!(
            "{}-g{group}-v{variant}",
            if mode == RadiusMode::Fixed {
                "fixed"
            } else {
                "variable"
            }
        ),
        resolution_px,
        origin_px,
        angle_rad: [a, b],
        radius_px: radii,
        noise_px,
        noise_bound_per_axis_px: noise_bound,
        quantization_px,
        label_below_10_deg: label([a, b], radii),
    }
}
/// Held-out groups (id % 10 == 8) and distribution-shift groups (== 9)
/// are deliberately unavailable until the candidate is frozen in M3.1.
pub fn generate_development(split: Split, mode: RadiusMode) -> Result<Vec<Scene>, Error> {
    if matches!(split, Split::HeldOut | Split::Shift) {
        return Err(Error::ReservedSplit);
    }
    let mut result = Vec::new();
    for group in 0..1000u32 {
        let residue = group % 10;
        if (split == Split::Train && residue < 6)
            || (split == Split::Validation && (6..8).contains(&residue))
        {
            for variant in 0..4 {
                result.push(make_scene(group, variant, mode, false));
            }
        }
    }
    Ok(result)
}
/// Frozen synthetic source: coordinate origin is known exactly; screen y is converted to y-up.
pub fn source(scene: &Scene, mode: InputMode) -> Observation {
    let mut xy = [[0.0; 2]; 2];
    let mut error_radius_px = [0.0; 2];
    for p in 0..2 {
        let vec = [
            scene.radius_px[p] * scene.angle_rad[p].cos(),
            scene.radius_px[p] * scene.angle_rad[p].sin(),
        ];
        for (axis, component) in vec.into_iter().enumerate() {
            let value = component + scene.noise_px[p][axis];
            let sign = if axis == 0 { 1.0 } else { -1.0 };
            let absolute = scene.origin_px[axis] + sign * value;
            let observed = match mode {
                InputMode::Continuous => absolute,
                InputMode::Quantized => {
                    (absolute / scene.quantization_px).round() * scene.quantization_px
                }
            };
            xy[p][axis] = sign * (observed - scene.origin_px[axis]);
            if xy[p][axis] == 0.0 {
                xy[p][axis] = 0.0;
            } // canonicalise signed zero for collision keys
        }
        let per_axis = scene.noise_bound_per_axis_px
            + if mode == InputMode::Quantized {
                scene.quantization_px / 2.0
            } else {
                0.0
            };
        error_radius_px[p] = std::f64::consts::SQRT_2 * per_axis + 1e-12;
    }
    Observation {
        xy_px: xy,
        error_radius_px,
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Route {
    Atan2,
    Normalize,
    Indexed,
    AlwaysAbove,
}
pub struct IndexedAdapter {
    values: Vec<[f64; 2]>,
}
impl Default for IndexedAdapter {
    fn default() -> Self {
        Self {
            values: (0..INDEX_BINS)
                .map(|i| {
                    let a = TAU * i as f64 / INDEX_BINS as f64;
                    [a.cos(), a.sin()]
                })
                .collect(),
        }
    }
}
impl IndexedAdapter {
    pub fn storage_bytes(&self) -> usize {
        self.values.len() * std::mem::size_of::<[f64; 2]>()
    }
}

/// Unsupported, nonfinite, zero and norms below MIN_NORM_PX abstain.
/// Source error balls containing the origin cannot support a bounded direction.
pub fn adapt(input: &Observation, route: Route, index: &IndexedAdapter) -> Option<ReceiverInput> {
    if route == Route::AlwaysAbove {
        return None;
    }
    let mut output = ReceiverInput {
        cos_sin: [[0.0; 2]; 2],
        angle_uncertainty_deg: [0.0; 2],
    };
    for i in 0..2 {
        let [x, y] = input.xy_px[i];
        let e = input.error_radius_px[i];
        if !x.is_finite() || !y.is_finite() || !e.is_finite() || e < 0.0 {
            return None;
        }
        let norm = x.hypot(y);
        if !norm.is_finite() || norm < MIN_NORM_PX || e >= norm {
            return None;
        }
        let error = (e / norm).asin().to_degrees() + FP_ALLOWANCE_DEG;
        output.cos_sin[i] = match route {
            Route::Atan2 => {
                let a = crate::m21::cartesian_angle_rad(x, y)?;
                [a.cos(), a.sin()]
            }
            Route::Normalize => [x / norm, y / norm],
            Route::Indexed => {
                let a = crate::m21::cartesian_angle_rad(x, y)?.rem_euclid(TAU);
                let k = ((a / TAU * INDEX_BINS as f64).round() as usize) % INDEX_BINS;
                output.angle_uncertainty_deg[i] += 180.0 / INDEX_BINS as f64;
                index.values[k]
            }
            Route::AlwaysAbove => unreachable!(),
        };
        output.angle_uncertainty_deg[i] += error;
    }
    Some(output)
}
pub fn receiver(input: &ReceiverInput) -> Option<Decision> {
    for i in 0..2 {
        let [c, s] = input.cos_sin[i];
        let error = input.angle_uncertainty_deg[i];
        if !c.is_finite()
            || !s.is_finite()
            || !error.is_finite()
            || error < 0.0
            || (c.hypot(s) - 1.0).abs() > 1e-10
        {
            return None;
        }
    }
    let [[c1, s1], [c2, s2]] = input.cos_sin;
    let angle = (s1 * c2 - c1 * s2)
        .abs()
        .atan2(c1 * c2 + s1 * s2)
        .to_degrees();
    let uncertainty =
        input.angle_uncertainty_deg[0] + input.angle_uncertainty_deg[1] + FP_ALLOWANCE_DEG;
    Some(classify(angle, uncertainty, 10.0, f64::MAX))
}
pub fn run(input: &Observation, route: Route, index: &IndexedAdapter) -> Decision {
    if route == Route::AlwaysAbove {
        return Decision::AtOrAbove;
    }
    adapt(input, route, index)
        .and_then(|v| receiver(&v))
        .unwrap_or(Decision::Abstain)
}
/// Buffer length mismatch leaves output untouched; all observations are processed in order.
pub fn run_batch(
    inputs: &[Observation],
    route: Route,
    index: &IndexedAdapter,
    output: &mut [Decision],
) -> Result<(), Error> {
    if inputs.len() != output.len() {
        return Err(Error::OutputLength);
    }
    for (input, slot) in inputs.iter().zip(output) {
        *slot = run(input, route, index);
    }
    Ok(())
}
