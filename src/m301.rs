//! M3.0.1 representation controls. This module does not train candidates.
use crate::{
    m2::Decision,
    m3::{self, IndexedAdapter, Observation, ReceiverInput, Route},
};
use serde::{Deserialize, Serialize};

pub const REPRESENTATION_REVISION: &str = "m3.0.1.representation.v1";
const DOMAIN: f64 = 256.0;
const ROUNDTRIP_ALLOWANCE: f64 = 1e-9;
const ROT: f64 = std::f64::consts::FRAC_1_SQRT_2;

pub fn contracts() -> serde_json::Value {
    serde_json::json!({"representation":REPRESENTATION_REVISION,"source":m3::SOURCE_REVISION,"receiver":m3::RECEIVER_REVISION,"candidate_input":{"version":"m3.0.1.candidate_xy4.v1","fields":["a0","a1","b0","b1"],"precision":"f64","contains_transform_parameters":false,"contains_labels_or_identity":false},"transforms":[Transform::Identity,Transform::IndependentRotations,Transform::LinearMix,Transform::NonlinearShear],"domain":"finite source coordinates in [-256,256] pixels and error radii in [0,256] pixels","quantisation":"applied only by the unchanged source, before representation transformation"})
}

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum Transform {
    Identity,
    IndependentRotations,
    LinearMix,
    NonlinearShear,
}
#[derive(Clone, Copy, Debug, Serialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum Control {
    IdentityPassthrough,
    Uncorrected,
    SourceNormalization,
    KnownInverse,
    IndexedInverse,
    Constant,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Error {
    InvalidInput,
    WrongRepresentation,
}

/// The candidate receives these four numbers only. Transform parameters,
/// reference coordinates, identities, labels, and source uncertainty are not fields.
#[derive(Clone, Copy, Debug, Serialize)]
pub struct CandidateInput {
    pub values: [f64; 4],
}
/// An envelope carries wrapper-only uncertainty and a private representation tag.
#[derive(Clone, Copy, Debug)]
pub struct Encoded {
    candidate: CandidateInput,
    tag: Transform,
    source_values: [[f64; 2]; 2],
    source_error: [f64; 2],
    transformed_error: [f64; 2],
}
impl Encoded {
    pub fn candidate(&self) -> CandidateInput {
        self.candidate
    }
}
#[derive(Clone, Copy, Debug)]
pub struct Outcome {
    pub raw_features: Option<[[f64; 2]; 2]>,
    pub normalized: Option<ReceiverInput>,
    pub decision: Decision,
}

pub fn encode(input: &Observation, transform: Transform) -> Result<Encoded, Error> {
    let [a, b] = input.xy_px;
    if a.into_iter()
        .chain(b)
        .any(|v| !v.is_finite() || v.abs() > DOMAIN)
        || input
            .error_radius_px
            .into_iter()
            .any(|e| !e.is_finite() || !(0.0..=DOMAIN).contains(&e))
    {
        return Err(Error::InvalidInput);
    }
    let [x, y] = a;
    let [u, v] = b;
    let z = match transform {
        Transform::Identity => [x, y, u, v],
        Transform::IndependentRotations => [ROT * (x - y), ROT * (x + y), v, -u],
        Transform::LinearMix => [2.0 * x + 0.5 * u, 0.5 * y + 0.25 * v, 1.5 * u, 0.75 * v],
        Transform::NonlinearShear => [
            x + 16.0 * (u / 8.0).tanh(),
            y + 12.0 * (v / 8.0).tanh(),
            u,
            v,
        ],
    };
    if z.into_iter().any(|v| !v.is_finite()) {
        return Err(Error::InvalidInput);
    }
    let [ea, eb] = input.error_radius_px;
    let transformed_error = match transform {
        Transform::Identity => [ea, eb],
        Transform::IndependentRotations => [ea + ROUNDTRIP_ALLOWANCE, eb + ROUNDTRIP_ALLOWANCE],
        Transform::LinearMix => [
            2.0 * ea + 0.5 * eb + ROUNDTRIP_ALLOWANCE,
            1.5 * eb + ROUNDTRIP_ALLOWANCE,
        ],
        Transform::NonlinearShear => [
            ea + 2.0 * eb + ROUNDTRIP_ALLOWANCE,
            eb + ROUNDTRIP_ALLOWANCE,
        ],
    };
    if transformed_error.into_iter().any(|e| !e.is_finite()) {
        return Err(Error::InvalidInput);
    }
    Ok(Encoded {
        candidate: CandidateInput { values: z },
        tag: transform,
        source_values: input.xy_px,
        source_error: input.error_radius_px,
        transformed_error,
    })
}

/// Analytical inverse uses private experiment parameters and preserves the original error claim.
pub fn inverse(encoded: &Encoded, expected: Transform) -> Result<Observation, Error> {
    if encoded.tag != expected {
        return Err(Error::WrongRepresentation);
    }
    let [p, q, r, s] = encoded.candidate.values;
    let values = match encoded.tag {
        Transform::Identity => [p, q, r, s],
        Transform::IndependentRotations => [ROT * (p + q), ROT * (q - p), -s, r],
        Transform::LinearMix => {
            let u = r / 1.5;
            let v = s / 0.75;
            [(p - 0.5 * u) / 2.0, (q - 0.25 * v) / 0.5, u, v]
        }
        Transform::NonlinearShear => [
            p - 16.0 * (r / 8.0).tanh(),
            q - 12.0 * (s / 8.0).tanh(),
            r,
            s,
        ],
    };
    if values
        .into_iter()
        .any(|v| !v.is_finite() || v.abs() > DOMAIN + ROUNDTRIP_ALLOWANCE)
    {
        return Err(Error::InvalidInput);
    }
    let extra = if expected == Transform::Identity {
        0.0
    } else {
        ROUNDTRIP_ALLOWANCE
    };
    Ok(Observation {
        xy_px: [[values[0], values[1]], [values[2], values[3]]],
        error_radius_px: encoded.source_error.map(|v| v + extra),
    })
}

/// All baselines share M3.0's receiver and normalization/validity policy.
pub fn adapt_control(
    source: &Observation,
    encoded: &Encoded,
    control: Control,
    index: &IndexedAdapter,
) -> (Option<[[f64; 2]; 2]>, Option<ReceiverInput>) {
    if source.xy_px != encoded.source_values || source.error_radius_px != encoded.source_error {
        return (None, None);
    }
    if control == Control::Constant {
        return (None, None);
    }
    let observation = match control {
        Control::SourceNormalization => *source,
        Control::IdentityPassthrough | Control::Uncorrected => {
            let [a, b, c, d] = encoded.candidate.values;
            Observation {
                xy_px: [[a, b], [c, d]],
                error_radius_px: encoded.transformed_error,
            }
        }
        Control::KnownInverse | Control::IndexedInverse => match inverse(encoded, encoded.tag) {
            Ok(v) => v,
            Err(_) => return (None, None),
        },
        Control::Constant => unreachable!(),
    };
    let method = if control == Control::IndexedInverse {
        Route::Indexed
    } else {
        Route::Normalize
    };
    let normalized = m3::adapt(&observation, method, index);
    let raw_features = normalized.as_ref().map(|value| match control {
        Control::SourceNormalization | Control::IndexedInverse => value.cos_sin,
        _ => observation.xy_px,
    });
    (raw_features, normalized)
}
pub fn evaluate(
    source: &Observation,
    encoded: &Encoded,
    control: Control,
    index: &IndexedAdapter,
) -> Outcome {
    if source.xy_px != encoded.source_values || source.error_radius_px != encoded.source_error {
        return Outcome {
            raw_features: None,
            normalized: None,
            decision: Decision::Abstain,
        };
    }
    if control == Control::Constant {
        return Outcome {
            raw_features: None,
            normalized: None,
            decision: Decision::AtOrAbove,
        };
    }
    let (raw_features, normalized) = adapt_control(source, encoded, control, index);
    let decision = normalized
        .as_ref()
        .and_then(m3::receiver)
        .unwrap_or(Decision::Abstain);
    Outcome {
        raw_features,
        normalized,
        decision,
    }
}
pub fn evaluate_batch(
    source: &[Observation],
    encoded: &[Encoded],
    control: Control,
    index: &IndexedAdapter,
    out: &mut [Outcome],
) -> Result<(), Error> {
    if source.len() != encoded.len() || source.len() != out.len() {
        return Err(Error::InvalidInput);
    }
    for ((source, encoded), slot) in source.iter().zip(encoded).zip(out) {
        *slot = evaluate(source, encoded, control, index);
    }
    Ok(())
}
