//! Development-only, group-scoped access to the frozen M3.0 generator.
use crate::{m3, m301};
use serde::{Deserialize, Serialize};

#[allow(dead_code)]
mod frozen_copy {
    include!(concat!(env!("OUT_DIR"), "/m31_frozen.rs"));
    pub(super) fn allowed_scene(group: u32, variant: u8, mode: RadiusMode) -> Scene {
        make_scene(group, variant, mode, false)
    }
}
#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum Role {
    Train,
    EarlyStopping,
    Tuning,
    Calibration,
    Selection,
}
pub fn role_for(group: u32) -> Option<Role> {
    match group % 10 {
        0..=5 => Some(Role::Train),
        6 | 7 => match (group / 10) % 5 {
            0 => Some(Role::EarlyStopping),
            1 => Some(Role::Tuning),
            2 => Some(Role::Calibration),
            3 => Some(Role::Selection),
            _ => None,
        },
        _ => None,
    }
}
/// Only groups assigned to the requested allowed role are ever constructed.
pub fn scenes(role: Role, mode: m3::RadiusMode) -> Vec<m3::Scene> {
    let mut scenes = Vec::new();
    for group in 0..1000u32 {
        if role_for(group) != Some(role) {
            continue;
        }
        let frozen_mode = match mode {
            m3::RadiusMode::Fixed => frozen_copy::RadiusMode::Fixed,
            m3::RadiusMode::Variable => frozen_copy::RadiusMode::Variable,
        };
        for variant in 0..4 {
            let s = frozen_copy::allowed_scene(group, variant, frozen_mode);
            scenes.push(m3::Scene {
                dataset_revision: m3::DATASET_REVISION,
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
                label_below_10_deg: s.label_below_10_deg,
            });
        }
    }
    scenes
}
#[derive(Serialize)]
pub struct Row {
    pub group_id: u32,
    pub variant: u8,
    pub observation_id: String,
    pub resolution_px: u16,
    pub angle_rad: [f64; 2],
    pub label: Option<bool>,
    pub noise_bound_per_axis_px: f64,
    pub quantization_px: f64,
    pub candidate: [f64; 4],
    pub source: [[f64; 2]; 2],
    pub source_error: [f64; 2],
    pub source_valid: bool,
    pub target_direction: Option<[[f64; 2]; 2]>,
    pub source_decision: crate::m2::Decision,
    pub inverse_decision: crate::m2::Decision,
    pub uncorrected_decision: crate::m2::Decision,
    pub indexed_decision: crate::m2::Decision,
    pub atan2_decision: crate::m2::Decision,
    pub constant_decision: crate::m2::Decision,
}
pub fn rows(
    role: Role,
    radius: m3::RadiusMode,
    input: m3::InputMode,
    transform: m301::Transform,
) -> Vec<Row> {
    let index = m3::IndexedAdapter::default();
    scenes(role, radius)
        .into_iter()
        .map(|s| {
            let observation = m3::source(&s, input);
            let encoded = m301::encode(&observation, transform)
                .expect("frozen development representation domain");
            let target = m3::adapt(&observation, m3::Route::Normalize, &index);
            let source_decision = m3::run(&observation, m3::Route::Normalize, &index);
            let inverse_decision =
                m301::evaluate(&observation, &encoded, m301::Control::KnownInverse, &index)
                    .decision;
            Row {
                group_id: s.group_id,
                variant: s.variant,
                observation_id: s.observation_id,
                resolution_px: s.resolution_px,
                angle_rad: s.angle_rad,
                label: s.label_below_10_deg,
                noise_bound_per_axis_px: s.noise_bound_per_axis_px,
                quantization_px: s.quantization_px,
                candidate: encoded.candidate().values,
                source: observation.xy_px,
                source_error: observation.error_radius_px,
                source_valid: target.is_some(),
                target_direction: target.map(|t| t.cos_sin),
                source_decision,
                inverse_decision,
                uncorrected_decision: m301::evaluate(
                    &observation,
                    &encoded,
                    m301::Control::Uncorrected,
                    &index,
                )
                .decision,
                indexed_decision: m301::evaluate(
                    &observation,
                    &encoded,
                    m301::Control::IndexedInverse,
                    &index,
                )
                .decision,
                atan2_decision: m3::run(&observation, m3::Route::Atan2, &index),
                constant_decision: m301::evaluate(
                    &observation,
                    &encoded,
                    m301::Control::Constant,
                    &index,
                )
                .decision,
            }
        })
        .collect()
}
