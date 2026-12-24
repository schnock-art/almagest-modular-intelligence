//! Experimental M3.1.1 wrapper; the frozen M3.1 reference remains unchanged.
use crate::{
    m2::Decision,
    m3::{self, IndexedAdapter, Observation, ReceiverInput},
    m31_model::{Bound, Outcome, Wrapper},
};

/// The angular allowance is copied from the frozen M3.0 source contract.
const FP_DEG: f64 = 1e-9;

pub struct Trace {
    pub outcome: Outcome,
    pub features: Option<ReceiverInput>,
}

/// Set `reference` to trace the frozen source-normalizing route. The optimized
/// route postpones source normalization until a fallback is actually needed.
pub fn run(
    wrapper: &Wrapper,
    model: &Bound<'_>,
    input: [f64; 4],
    source: &Observation,
    index: &IndexedAdapter,
    protected: bool,
    reference: bool,
) -> Trace {
    let abstain = || Trace {
        outcome: Outcome {
            decision: Decision::Abstain,
            fallback: false,
        },
        features: None,
    };
    if wrapper
        .calibration_deg
        .iter()
        .chain(&wrapper.training_norm_min)
        .chain(&wrapper.training_norm_max)
        .any(|v| !v.is_finite() || *v < 0.0)
        || (0..2).any(|i| wrapper.training_norm_min[i] > wrapper.training_norm_max[i])
    {
        return abstain();
    }
    let mut norms = [0.0; 2];
    let mut features = ReceiverInput {
        cos_sin: [[0.0; 2]; 2],
        angle_uncertainty_deg: [0.0; 2],
    };
    if reference {
        let Some(v) = m3::adapt(source, m3::Route::Normalize, index) else {
            return abstain();
        };
        features = v;
        for (i, n) in norms.iter_mut().enumerate() {
            *n = source.xy_px[i][0].hypot(source.xy_px[i][1]);
        }
    } else {
        for (i, n) in norms.iter_mut().enumerate() {
            let [x, y] = source.xy_px[i];
            let e = source.error_radius_px[i];
            if !x.is_finite() || !y.is_finite() || !e.is_finite() || e < 0.0 {
                return abstain();
            }
            *n = x.hypot(y);
            if !n.is_finite() || *n < m3::MIN_NORM_PX || e >= *n {
                return abstain();
            }
            features.angle_uncertainty_deg[i] = (e / *n).asin().to_degrees() + FP_DEG;
        }
    }
    let outside = (0..2).any(|i| {
        norms[i] < wrapper.training_norm_min[i] || norms[i] > wrapper.training_norm_max[i]
    });
    let normalized = model.infer(input).ok().and_then(|v| {
        let mut out = [[0.0; 2]; 2];
        for i in 0..2 {
            let n = v[2 * i].hypot(v[2 * i + 1]);
            if !n.is_finite() || n == 0.0 {
                return None;
            }
            out[i] = [v[2 * i] / n, v[2 * i + 1] / n];
        }
        Some(out)
    });
    let fallback = protected && (outside || normalized.is_none());
    if fallback {
        if !reference {
            for (i, n) in norms.iter().enumerate() {
                features.cos_sin[i] = [source.xy_px[i][0] / n, source.xy_px[i][1] / n];
            }
        }
    } else {
        let Some(v) = normalized else {
            return abstain();
        };
        features.cos_sin = v;
        for i in 0..2 {
            features.angle_uncertainty_deg[i] += wrapper.calibration_deg[i];
        }
    }
    let decision = m3::receiver(&features).unwrap_or(Decision::Abstain);
    Trace {
        outcome: Outcome { decision, fallback },
        features: Some(features),
    }
}
