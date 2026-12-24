//! Versioned, bounded CPU inference for M3.1 artifacts. No training occurs here.
use serde::{Deserialize, Serialize};

pub const SCHEMA: &str = "ami.m31.adapter.v1";
pub const FROZEN_PROTOCOL: &str = "cda72db62a371ce8682b7a21659d5ed290ce1054";
#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum Family {
    Linear,
    Relu64x2,
}
#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum Objective {
    Direction,
    Cartesian,
}
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Layer {
    pub input: usize,
    pub output: usize,
    pub weights: Vec<f64>,
    pub bias: Vec<f64>,
}
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Artifact {
    pub schema: String,
    pub protocol_commit: String,
    pub family: Family,
    pub objective: Objective,
    pub layers: Vec<Layer>,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Error {
    InvalidArtifact,
    InvalidInput,
    OutputLength,
}
/// A validated immutable artifact can be reused without rescanning its weights.
pub struct Bound<'a>(&'a Artifact);
impl Bound<'_> {
    pub fn infer(&self, input: [f64; 4]) -> Result<[f64; 4], Error> {
        self.0.infer_valid(input)
    }
}

/// Development-calibrated allowances are empirical, not certified bounds.
#[derive(Clone, Copy, Debug)]
pub struct Wrapper {
    pub calibration_deg: [f64; 2],
    pub training_norm_min: [f64; 2],
    pub training_norm_max: [f64; 2],
}
#[derive(Clone, Copy, Debug)]
pub struct Outcome {
    pub decision: crate::m2::Decision,
    pub fallback: bool,
}
impl Wrapper {
    /// Runs a prevalidated model with caller-owned observation and output buffers.
    pub fn run_batch(
        &self,
        model: &Bound<'_>,
        observations: &[(crate::m3::Observation, [f64; 4])],
        index: &crate::m3::IndexedAdapter,
        protected: bool,
        output: &mut [Outcome],
    ) -> Result<(), Error> {
        if observations.len() != output.len() {
            return Err(Error::OutputLength);
        }
        for ((source, input), slot) in observations.iter().zip(output) {
            *slot = self.run(model, *input, source, index, protected);
        }
        Ok(())
    }
    pub fn run(
        &self,
        model: &Bound<'_>,
        input: [f64; 4],
        source: &crate::m3::Observation,
        index: &crate::m3::IndexedAdapter,
        protected: bool,
    ) -> Outcome {
        use crate::{m2::Decision, m3};
        let abstain = Outcome {
            decision: Decision::Abstain,
            fallback: false,
        };
        if self
            .calibration_deg
            .iter()
            .chain(&self.training_norm_min)
            .chain(&self.training_norm_max)
            .any(|v| !v.is_finite() || *v < 0.0)
            || (0..2).any(|i| self.training_norm_min[i] > self.training_norm_max[i])
        {
            return abstain;
        }
        let Some(mut features) = m3::adapt(source, m3::Route::Normalize, index) else {
            return abstain;
        };
        let outside = (0..2).any(|i| {
            let [x, y] = source.xy_px[i];
            let n = x.hypot(y);
            n < self.training_norm_min[i] || n > self.training_norm_max[i]
        });
        let raw = model.infer(input).ok();
        let normalized = raw.and_then(|v| {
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
        if !fallback {
            let Some(values) = normalized else {
                return abstain;
            };
            features.cos_sin = values;
            for i in 0..2 {
                features.angle_uncertainty_deg[i] += self.calibration_deg[i];
            }
        }
        Outcome {
            decision: m3::receiver(&features).unwrap_or(Decision::Abstain),
            fallback,
        }
    }
}
impl Artifact {
    pub fn bind(&self) -> Result<Bound<'_>, Error> {
        self.validate()?;
        Ok(Bound(self))
    }
    pub fn validate(&self) -> Result<(), Error> {
        if self.schema != SCHEMA || self.protocol_commit != FROZEN_PROTOCOL {
            return Err(Error::InvalidArtifact);
        }
        let shape: &[(usize, usize)] = match self.family {
            Family::Linear => &[(4, 4)],
            Family::Relu64x2 => &[(4, 64), (64, 64), (64, 4)],
        };
        if self.layers.len() != shape.len() {
            return Err(Error::InvalidArtifact);
        }
        for (l, (i, o)) in self.layers.iter().zip(shape) {
            if l.input != *i
                || l.output != *o
                || l.weights.len() != i * o
                || l.bias.len() != *o
                || l.weights.iter().chain(&l.bias).any(|v| !v.is_finite())
            {
                return Err(Error::InvalidArtifact);
            }
        }
        Ok(())
    }
    pub fn parameter_count(&self) -> usize {
        self.layers
            .iter()
            .map(|l| l.weights.len() + l.bias.len())
            .sum()
    }
    pub fn infer(&self, input: [f64; 4]) -> Result<[f64; 4], Error> {
        self.validate()?;
        self.infer_valid(input)
    }
    fn infer_valid(&self, input: [f64; 4]) -> Result<[f64; 4], Error> {
        if input.iter().any(|v| !v.is_finite()) {
            return Err(Error::InvalidInput);
        }
        let mut a = [0.0; 64];
        let mut b = [0.0; 64];
        a[..4].copy_from_slice(&input);
        for (layer_no, layer) in self.layers.iter().enumerate() {
            for (j, output) in b.iter_mut().enumerate().take(layer.output) {
                let mut value = layer.bias[j];
                for (i, &value_in) in a.iter().enumerate().take(layer.input) {
                    value += value_in * layer.weights[i * layer.output + j];
                }
                if !value.is_finite() {
                    return Err(Error::InvalidInput);
                }
                if layer_no + 1 < self.layers.len() {
                    value = value.max(0.0);
                }
                *output = value;
            }
            std::mem::swap(&mut a, &mut b);
        }
        Ok([a[0], a[1], a[2], a[3]])
    }
    pub fn infer_batch(
        &self,
        inputs: &[[f64; 4]],
        outputs: &mut [Result<[f64; 4], Error>],
    ) -> Result<(), Error> {
        if inputs.len() != outputs.len() {
            return Err(Error::OutputLength);
        }
        self.validate()?;
        for (input, output) in inputs.iter().zip(outputs) {
            *output = self.infer_valid(*input);
        }
        Ok(())
    }
}
