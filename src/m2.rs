//! Bounded, deterministic synthetic composition. This is not a graph executor.
use super::Representation as R;
use serde::{Deserialize, Serialize};
use std::f64::consts::TAU;

const SAMPLES: [f64; 17] = [
    0.0,
    0.3826834323650898,
    std::f64::consts::FRAC_1_SQRT_2,
    0.9238795325112867,
    1.0,
    0.9238795325112867,
    std::f64::consts::FRAC_1_SQRT_2,
    0.3826834323650898,
    0.0,
    -0.3826834323650898,
    -std::f64::consts::FRAC_1_SQRT_2,
    -0.9238795325112867,
    -1.0,
    -0.9238795325112867,
    -std::f64::consts::FRAC_1_SQRT_2,
    -0.3826834323650898,
    0.0,
];
// Analytic linear interpolation bound 90*(TAU/16)^2/8 plus a numerical allowance.
const APPROX_ERROR: f64 = 90.0 * (TAU / 16.0) * (TAU / 16.0) / 8.0 + 1e-9;
const NUMERIC_ALLOWANCE: f64 = 1e-9;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Implementation {
    Analytical,
    Table,
    Relu,
    Indexed,
    TurnsToDegrees,
    Arithmetic,
    Trigonometric,
    Threshold,
}

#[derive(Clone, Copy, Debug, Serialize)]
pub struct Module {
    pub capability: &'static str,
    pub implementation: &'static str,
    pub input_contract: &'static str,
    pub output_contract: &'static str,
    pub input_representation: super::Representation,
    pub output_representation: super::Representation,
    pub domain: &'static str,
    pub accuracy: &'static str,
    #[serde(skip)]
    implementation_fn: Implementation,
}

const MODULES: [Module; 8] = [
    Module {
        capability: "longitude_producer.v1",
        implementation: "periodic_analytic.v1",
        input_contract: "synthetic_timestamp.v1",
        input_representation: super::Representation::SyntheticTimestampV1,
        output_contract: "longitude.turn.v1",
        output_representation: super::Representation::LongitudeTurnsV1,
        domain: "finite t in [0,16], channels 0 and 1",
        accuracy: "1e-9 degrees numerical allowance, not certified",
        implementation_fn: Implementation::Analytical,
    },
    Module {
        capability: "longitude_producer.v1",
        implementation: "linear_table.v1",
        input_contract: "synthetic_timestamp.v1",
        input_representation: super::Representation::SyntheticTimestampV1,
        output_contract: "longitude.deg.v1",
        output_representation: super::Representation::LongitudeDegreesV1,
        domain: "finite t in [0,16], channels 0 and 1",
        accuracy: "linear interpolation bound plus 1e-9 degrees numerical allowance",
        implementation_fn: Implementation::Table,
    },
    Module {
        capability: "longitude_producer.v1",
        implementation: "relu_piecewise.v1",
        input_contract: "synthetic_timestamp.v1",
        input_representation: super::Representation::SyntheticTimestampV1,
        output_contract: "longitude.deg.v1",
        output_representation: super::Representation::LongitudeDegreesV1,
        domain: "finite t in [0,16], channels 0 and 1",
        accuracy: "linear interpolation bound plus 1e-9 degrees numerical allowance",
        implementation_fn: Implementation::Relu,
    },
    Module {
        capability: "longitude_producer.v1",
        implementation: "indexed_piecewise.v1",
        input_contract: "synthetic_timestamp.v1",
        input_representation: super::Representation::SyntheticTimestampV1,
        output_contract: "longitude.deg.v1",
        output_representation: super::Representation::LongitudeDegreesV1,
        domain: "finite t in [0,16], channels 0 and 1",
        accuracy: "linear interpolation bound plus 1e-9 degrees numerical allowance",
        implementation_fn: Implementation::Indexed,
    },
    Module {
        capability: "unit_adapter.v1",
        implementation: "turn_to_deg.v1",
        input_contract: "longitude.turn.v1",
        input_representation: super::Representation::LongitudeTurnsV1,
        output_contract: "longitude.deg.v1",
        output_representation: super::Representation::LongitudeDegreesV1,
        domain: "finite value in [0,1)",
        accuracy: "floating-point rounding included in numerical allowance",
        implementation_fn: Implementation::TurnsToDegrees,
    },
    Module {
        capability: "angular_separation.v1",
        implementation: "separation_arithmetic.v1",
        input_contract: "two longitude.deg.v1, equal frame and observation identity",
        input_representation: super::Representation::LongitudePairDegreesV1,
        output_contract: "angular_distance.deg.v1",
        output_representation: super::Representation::AngularDistanceDegreesV1,
        domain: "finite degrees in [0,360)",
        accuracy: "1e-9 degrees numerical allowance, not certified",
        implementation_fn: Implementation::Arithmetic,
    },
    Module {
        capability: "angular_separation.v1",
        implementation: "separation_trigonometric.v1",
        input_contract: "two longitude.deg.v1, equal frame and observation identity",
        input_representation: super::Representation::LongitudePairDegreesV1,
        output_contract: "angular_distance.deg.v1",
        output_representation: super::Representation::AngularDistanceDegreesV1,
        domain: "finite degrees in [0,360)",
        accuracy: "1e-9 degrees numerical allowance, not certified",
        implementation_fn: Implementation::Trigonometric,
    },
    Module {
        capability: "threshold.v1",
        implementation: "interval_threshold.v1",
        input_contract: "angular_distance.deg.v1 with uncertainty",
        input_representation: super::Representation::AngularDistanceWithUncertaintyV1,
        output_contract: "threshold_decision.v1",
        output_representation: super::Representation::ThresholdDecisionV1,
        domain: "threshold in [0,180], nonnegative finite uncertainty tolerance",
        accuracy: "abstains when interval or tolerance prevents decision",
        implementation_fn: Implementation::Threshold,
    },
];

#[derive(Clone, Debug)]
pub struct Registry {
    pub modules: Vec<&'static Module>,
}
impl Default for Registry {
    fn default() -> Self {
        Self {
            modules: MODULES.iter().collect(),
        }
    }
}
impl Registry {
    pub fn descriptions(&self) -> &[&'static Module] {
        &self.modules
    }
    fn resolve(&self, id: &str, capability: &str) -> Result<&'static Module, M2Error> {
        let mut candidates = self
            .modules
            .iter()
            .copied()
            .filter(|m| m.implementation == id && m.capability == capability);
        let first = candidates.next().ok_or(M2Error::UnknownModule)?;
        if candidates.next().is_some() {
            return Err(M2Error::AmbiguousModule);
        }
        Ok(first)
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum M2Error {
    UnknownModule,
    AmbiguousModule,
    IncompatibleContract,
    StalePlan,
    InvalidTimestamp,
    InvalidIdentity,
    InvalidThreshold,
    InvalidTolerance,
    OutputLength,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Config {
    pub producer_a: String,
    pub producer_b: String,
    pub solver: String,
    pub threshold: f64,
    pub max_uncertainty: f64,
}
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Input {
    pub timestamp: f64,
    pub observation_id: String,
}

#[derive(Clone, Debug, Serialize)]
pub struct Plan {
    producer_a: &'static str,
    producer_b: &'static str,
    solver: &'static str,
    adapters: [Option<&'static str>; 2],
    threshold: f64,
    max_uncertainty: f64,
    #[serde(skip)]
    modules: [&'static Module; 4],
}

pub fn plan(config: &Config, registry: &Registry) -> Result<Plan, M2Error> {
    if !config.threshold.is_finite() || !(0.0..=180.0).contains(&config.threshold) {
        return Err(M2Error::InvalidThreshold);
    }
    if !config.max_uncertainty.is_finite() || config.max_uncertainty < 0.0 {
        return Err(M2Error::InvalidTolerance);
    }
    let a = registry.resolve(&config.producer_a, "longitude_producer.v1")?;
    let b = registry.resolve(&config.producer_b, "longitude_producer.v1")?;
    let solver = registry.resolve(&config.solver, "angular_separation.v1")?;
    let threshold = registry.resolve("interval_threshold.v1", "threshold.v1")?;
    let adapter = |m: &Module| -> Result<Option<&'static str>, M2Error> {
        match m.output_representation {
            R::LongitudeDegreesV1 => Ok(None),
            R::LongitudeTurnsV1 => {
                let a = registry.resolve("turn_to_deg.v1", "unit_adapter.v1")?;
                if a.input_representation != m.output_representation
                    || a.output_representation != R::LongitudeDegreesV1
                {
                    return Err(M2Error::IncompatibleContract);
                }
                Ok(Some(a.implementation))
            }
            _ => Err(M2Error::IncompatibleContract),
        }
    };
    if a.input_representation != R::SyntheticTimestampV1
        || b.input_representation != R::SyntheticTimestampV1
        || solver.input_representation != R::LongitudePairDegreesV1
        || solver.output_representation != R::AngularDistanceDegreesV1
        || threshold.input_representation != R::AngularDistanceWithUncertaintyV1
        || threshold.output_representation != R::ThresholdDecisionV1
    {
        return Err(M2Error::IncompatibleContract);
    }
    Ok(Plan {
        producer_a: a.implementation,
        producer_b: b.implementation,
        solver: solver.implementation,
        adapters: [adapter(a)?, adapter(b)?],
        threshold: config.threshold,
        max_uncertainty: config.max_uncertainty,
        modules: [a, b, solver, threshold],
    })
}

fn valid_plan(p: &Plan, registry: &Registry) -> bool {
    p.modules.iter().all(|m| {
        registry
            .resolve(m.implementation, m.capability)
            .is_ok_and(|current| std::ptr::eq(*m, current))
    }) && p.adapters.iter().flatten().all(|id| {
        registry.resolve(id, "unit_adapter.v1").is_ok_and(|m| {
            m.implementation_fn == Implementation::TurnsToDegrees
                && m.input_representation == R::LongitudeTurnsV1
                && m.output_representation == R::LongitudeDegreesV1
        })
    })
}

#[derive(Clone, Copy, Debug, PartialEq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Decision {
    Below,
    AtOrAbove,
    Abstain,
}
/// Circular angular distance for already validated angles in degrees.
pub fn circular_distance(a: f64, b: f64) -> f64 {
    let d = (a - b).abs();
    d.min(360.0 - d)
}
/// Classification of a distance interval; uncertainty must already be admissible.
pub fn classify(distance: f64, uncertainty: f64, threshold: f64, tolerance: f64) -> Decision {
    if uncertainty > tolerance {
        Decision::Abstain
    } else if distance + uncertainty < threshold {
        Decision::Below
    } else if distance - uncertainty >= threshold {
        Decision::AtOrAbove
    } else {
        Decision::Abstain
    }
}
#[derive(Clone, Debug, Serialize)]
pub struct Measurement<'a> {
    pub producer: &'static str,
    pub channel: usize,
    pub kind: &'static str,
    pub unit: &'static str,
    pub frame: &'static str,
    pub observation_id: &'a str,
    pub timestamp: f64,
    pub value: f64,
    pub uncertainty_deg: f64,
}
#[derive(Clone, Debug, Serialize)]
pub struct ResultValue<'a> {
    pub sources: [Measurement<'a>; 2],
    pub converted_degrees: [f64; 2],
    pub adapters: [Option<&'static str>; 2],
    pub distance_kind: &'static str,
    pub distance_unit: &'static str,
    pub distance_deg: f64,
    pub uncertainty_deg: f64,
    pub decision: Decision,
}

fn produce(module: &Module, t: f64, channel: usize) -> (f64, f64) {
    let x = (t + if channel == 0 { 0.0 } else { 4.0 }) % 16.0;
    let value = match module.implementation_fn {
        Implementation::Analytical => {
            return (
                (180.0 + 90.0 * (TAU * x / 16.0).sin()) / 360.0,
                NUMERIC_ALLOWANCE,
            );
        }
        Implementation::Table => {
            let i = x.floor() as usize;
            SAMPLES[i] * (1.0 - (x - i as f64)) + SAMPLES[i + 1] * (x - i as f64)
        }
        Implementation::Indexed => {
            let i = x.floor() as usize;
            SAMPLES[i] + (SAMPLES[i + 1] - SAMPLES[i]) * (x - i as f64)
        }
        Implementation::Relu => {
            let mut y = SAMPLES[0] + (SAMPLES[1] - SAMPLES[0]) * x;
            for i in 1..16 {
                y += (SAMPLES[i + 1] - 2.0 * SAMPLES[i] + SAMPLES[i - 1]) * (x - i as f64).max(0.0);
            }
            y
        }
        _ => unreachable!("producer implementation selected by registry"),
    };
    (180.0 + 90.0 * value, APPROX_ERROR)
}
fn run_valid<'a>(input: &'a Input, p: &Plan) -> Result<ResultValue<'a>, M2Error> {
    if !input.timestamp.is_finite() || !(0.0..=16.0).contains(&input.timestamp) {
        return Err(M2Error::InvalidTimestamp);
    }
    if input.observation_id.is_empty() {
        return Err(M2Error::InvalidIdentity);
    }
    let make = |i: usize| {
        let (value, uncertainty_deg) = produce(p.modules[i], input.timestamp, i);
        Measurement {
            producer: p.modules[i].implementation,
            channel: i,
            kind: "longitude.v1",
            unit: if p.adapters[i].is_some() {
                "turn"
            } else {
                "deg"
            },
            frame: super::FRAME,
            observation_id: &input.observation_id,
            timestamp: input.timestamp,
            value,
            uncertainty_deg,
        }
    };
    let sources = [make(0), make(1)];
    evaluate_valid(sources, p)
}
fn evaluate_valid<'a>(sources: [Measurement<'a>; 2], p: &Plan) -> Result<ResultValue<'a>, M2Error> {
    for (i, source) in sources.iter().enumerate() {
        let expected_unit = if p.adapters[i].is_some() {
            "turn"
        } else {
            "deg"
        };
        let limit = if expected_unit == "turn" { 1.0 } else { 360.0 };
        let representation = match (source.kind, source.unit, source.frame) {
            ("longitude.v1", "turn", super::FRAME) => Some(R::LongitudeTurnsV1),
            ("longitude.v1", "deg", super::FRAME) => Some(R::LongitudeDegreesV1),
            _ => None,
        };
        let expected_representation = if p.adapters[i].is_some() {
            R::LongitudeTurnsV1
        } else {
            R::LongitudeDegreesV1
        };
        let minimum_uncertainty = if p.modules[i].implementation_fn == Implementation::Analytical {
            NUMERIC_ALLOWANCE
        } else {
            APPROX_ERROR
        };
        if source.producer != p.modules[i].implementation
            || source.channel != i
            || representation != Some(expected_representation)
            || !source.value.is_finite()
            || !(0.0..limit).contains(&source.value)
            || !source.uncertainty_deg.is_finite()
            || source.uncertainty_deg < minimum_uncertainty
            || !source.timestamp.is_finite()
            || !(0.0..=16.0).contains(&source.timestamp)
        {
            return Err(M2Error::IncompatibleContract);
        }
        if source.observation_id.is_empty() {
            return Err(M2Error::InvalidIdentity);
        }
    }
    if sources[0].observation_id != sources[1].observation_id
        || sources[0].timestamp != sources[1].timestamp
    {
        return Err(M2Error::IncompatibleContract);
    }
    let convert = |i: usize| match p.adapters[i] {
        Some("turn_to_deg.v1") => sources[i].value * 360.0,
        None => sources[i].value,
        _ => unreachable!("validated adapter"),
    };
    let converted_degrees = [convert(0), convert(1)];
    if converted_degrees
        .iter()
        .any(|v| !v.is_finite() || *v < 0.0 || *v >= 360.0)
    {
        return Err(M2Error::IncompatibleContract);
    }
    let delta = (converted_degrees[0] - converted_degrees[1]).abs();
    let distance_deg = match p.modules[2].implementation_fn {
        Implementation::Arithmetic => circular_distance(converted_degrees[0], converted_degrees[1]),
        Implementation::Trigonometric => {
            let d = delta.to_radians();
            d.sin().abs().atan2(d.cos()).to_degrees()
        }
        _ => unreachable!("solver selected by registry"),
    };
    let uncertainty_deg =
        sources[0].uncertainty_deg + sources[1].uncertainty_deg + NUMERIC_ALLOWANCE;
    let decision = match p.modules[3].implementation_fn {
        Implementation::Threshold => classify(
            distance_deg,
            uncertainty_deg,
            p.threshold,
            p.max_uncertainty,
        ),
        _ => unreachable!("threshold selected by registry"),
    };
    Ok(ResultValue {
        sources,
        converted_degrees,
        adapters: p.adapters,
        distance_kind: "angular_distance.v1",
        distance_unit: "deg",
        distance_deg,
        uncertainty_deg,
        decision,
    })
}
pub fn execute<'a>(
    input: &'a Input,
    p: &Plan,
    registry: &Registry,
) -> Result<ResultValue<'a>, M2Error> {
    if !valid_plan(p, registry) {
        return Err(M2Error::StalePlan);
    }
    run_valid(input, p)
}
/// Reuse previously produced, typed measurements with the same plan and observation identity.
pub fn evaluate_intermediates<'a>(
    sources: [Measurement<'a>; 2],
    p: &Plan,
    registry: &Registry,
) -> Result<ResultValue<'a>, M2Error> {
    if !valid_plan(p, registry) {
        return Err(M2Error::StalePlan);
    }
    evaluate_valid(sources, p)
}

/// Checks the registry once, then processes in input order; each invalid input has its own error.
/// A stale plan or mismatched output length leaves the entire output buffer untouched.
pub fn execute_batch<'a>(
    inputs: &'a [Input],
    p: &Plan,
    registry: &Registry,
    output: &mut [Option<Result<ResultValue<'a>, M2Error>>],
) -> Result<(), M2Error> {
    if output.len() != inputs.len() {
        return Err(M2Error::OutputLength);
    }
    if !valid_plan(p, registry) {
        return Err(M2Error::StalePlan);
    }
    for (input, slot) in inputs.iter().zip(output) {
        *slot = Some(run_valid(input, p));
    }
    Ok(())
}
