//! M2.1 bounded adaptive precision and Cartesian orientation composition.
use crate::{
    Representation,
    m2::{self, Decision},
};
use serde::{Deserialize, Serialize};
use std::f64::consts::TAU;

const FP_ALLOWANCE: f64 = 1e-9;
const MAX_STAGES: usize = 6;

/// Human-readable bounded capability catalog with machine-readable endpoints.
pub fn descriptions() -> serde_json::Value {
    serde_json::json!([
        {"capability":"synthetic_longitude.v1","implementations":[{"stage":Stage::Table(16)},{"stage":Stage::Table(32)},{"stage":Stage::Table(64)},{"stage":Stage::Table(128)},{"stage":Stage::Table(256)},{"stage":Stage::Analytic}],"input":Representation::SyntheticTimestampV1,"output":Representation::LongitudeDegreesV1,"description":"Bounded periodic synthetic longitude with explicit error evidence"},
        {"capability":"orientation.v1","implementation":"cartesian_atan2.v1","input":Representation::CartesianVector2V1,"output":Representation::CartesianOrientationDegreesV1,"description":"Counterclockwise orientation from positive x in a Cartesian XY frame"},
        {"capability":"field_of_view.v1","implementation":"field_of_view_centre.v1","input":Representation::CartesianOrientationDegreesV1,"output":Representation::ThresholdDecisionV1,"description":"Classify orientation relative to a configured centre and half-width"}
    ])
}

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum Frame {
    GeocentricEclipticOfDate,
    CartesianXyCcwFromPositiveX,
}

/// Error estimates are claims, not interchangeable confidence guarantees.
#[derive(Clone, Copy, Debug, Serialize, Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case")]
pub enum Uncertainty {
    AnalyticBound {
        degrees: f64,
        floating_point_allowance: f64,
    },
    EmpiricalEstimate {
        degrees: f64,
    },
    Unknown,
}
#[derive(Clone, Copy, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct TrustPolicy {
    pub accept_conditional_floating_point: bool,
    pub accept_empirical: bool,
    pub accept_external: bool,
}
fn valid_uncertainty(u: Uncertainty) -> bool {
    match u {
        Uncertainty::AnalyticBound {
            degrees,
            floating_point_allowance,
        } => {
            degrees.is_finite()
                && degrees >= 0.0
                && floating_point_allowance.is_finite()
                && floating_point_allowance >= 0.0
        }
        Uncertainty::EmpiricalEstimate { degrees } => degrees.is_finite() && degrees >= 0.0,
        Uncertainty::Unknown => true,
    }
}
fn admitted(u: Uncertainty, p: TrustPolicy) -> Option<f64> {
    match u {
        Uncertainty::AnalyticBound {
            degrees,
            floating_point_allowance,
        } if degrees.is_finite()
            && degrees >= 0.0
            && floating_point_allowance.is_finite()
            && floating_point_allowance >= 0.0
            && (floating_point_allowance == 0.0 || p.accept_conditional_floating_point) =>
        {
            let s = degrees + floating_point_allowance;
            if s.is_finite() { Some(s) } else { None }
        }
        Uncertainty::EmpiricalEstimate { degrees }
            if p.accept_empirical && degrees.is_finite() && degrees >= 0.0 =>
        {
            Some(degrees)
        }
        _ => None,
    }
}

#[derive(Clone, Copy, Debug, Serialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
enum Origin {
    Engine,
    ExternalInput,
    Configuration,
}
/// Produced angles have private fields and cannot be deserialized or modified by callers.
///
/// ```compile_fail
/// fn alter(angle: &mut ami::m21::TrustedAngle<'_>) { angle.value_deg = 90.0; }
/// ```
#[derive(Clone, Debug, Serialize)]
pub struct TrustedAngle<'a> {
    representation: Representation,
    frame: Frame,
    observation_id: &'a str,
    timestamp: Option<f64>,
    value_deg: f64,
    uncertainty: Uncertainty,
    producer: &'static str,
    channel: u8,
    stage: Option<Stage>,
    origin: Origin,
    source_vector: Option<[f64; 2]>,
    source_uncertainty: Option<Uncertainty>,
}
impl TrustedAngle<'_> {
    pub fn value_deg(&self) -> f64 {
        self.value_deg
    }
    pub fn representation(&self) -> Representation {
        self.representation
    }
    pub fn uncertainty(&self) -> Uncertainty {
        self.uncertainty
    }
}
/// External values retain caller-supplied provenance and never become trusted producer outputs.
#[derive(Clone, Debug, Serialize)]
pub struct ExternalAngle<'a> {
    pub representation: Representation,
    pub frame: Frame,
    pub observation_id: &'a str,
    pub timestamp: Option<f64>,
    pub value_deg: f64,
    pub uncertainty: Uncertainty,
    pub provenance: &'a str,
}

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(tag = "kind", content = "intervals", rename_all = "snake_case")]
pub enum Stage {
    Table(u16),
    Analytic,
}
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Config {
    pub stages: Vec<Stage>,
    pub budget: usize,
    pub threshold_deg: f64,
    pub max_uncertainty_deg: f64,
    pub trust: TrustPolicy,
}
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Input {
    pub timestamp: f64,
    pub observation_id: String,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Error {
    InvalidPlan,
    InvalidThreshold,
    InvalidTolerance,
    InvalidTimestamp,
    InvalidIdentity,
    IncompatibleContract,
    InvalidValue,
    InvalidVector,
    OutputLength,
}

#[derive(Clone, Debug)]
struct Route {
    stage: Stage,
    values: Vec<f64>,
}
#[derive(Clone, Debug)]
pub struct Plan {
    routes: Vec<Route>,
    config: Config,
}
pub fn plan(config: &Config) -> Result<Plan, Error> {
    if !config.threshold_deg.is_finite() || !(0.0..=180.0).contains(&config.threshold_deg) {
        return Err(Error::InvalidThreshold);
    }
    if !config.max_uncertainty_deg.is_finite() || config.max_uncertainty_deg < 0.0 {
        return Err(Error::InvalidTolerance);
    }
    if config.stages.is_empty()
        || config.stages.len() > MAX_STAGES
        || config.budget == 0
        || config.budget > config.stages.len()
    {
        return Err(Error::InvalidPlan);
    }
    let mut routes = Vec::with_capacity(config.stages.len());
    let mut previous = 0;
    for (i, &stage) in config.stages.iter().enumerate() {
        let values = match stage {
            Stage::Table(n) if [16, 32, 64, 128, 256].contains(&n) && n > previous => {
                previous = n;
                (0..=n)
                    .map(|k| 180.0 + 90.0 * (TAU * (k as f64) / (n as f64)).sin())
                    .collect()
            }
            Stage::Analytic if i + 1 == config.stages.len() => Vec::new(),
            _ => return Err(Error::InvalidPlan),
        };
        routes.push(Route { stage, values });
    }
    Ok(Plan {
        routes,
        config: config.clone(),
    })
}
impl Plan {
    /// Payload bytes in sample vectors; excludes Vec headers, capacity overhead and allocator metadata.
    pub fn sample_storage_bytes(&self) -> usize {
        self.routes
            .iter()
            .map(|r| r.values.len() * std::mem::size_of::<f64>())
            .sum()
    }
}

#[derive(Clone, Copy, Debug, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Reason {
    Decided,
    ExceedsTolerance,
    IntervalOverlapsThreshold,
    UncertaintyNotAdmitted,
}
#[derive(Clone, Copy, Debug, Serialize)]
pub struct Attempt {
    pub stage: Stage,
    pub distance_deg: f64,
    pub uncertainty_deg: Option<f64>,
    pub decision: Decision,
    pub reason: Reason,
}
#[derive(Clone, Debug, Serialize)]
pub struct AdaptiveResult<'a> {
    sources: [TrustedAngle<'a>; 2],
    pub attempts: [Option<Attempt>; MAX_STAGES],
    pub attempts_used: usize,
    pub budget_exhausted: bool,
    pub decision: Decision,
}
impl<'a> AdaptiveResult<'a> {
    pub fn sources(&self) -> &[TrustedAngle<'a>; 2] {
        &self.sources
    }
}

fn check_threshold(threshold: f64, tolerance: f64) -> Result<(), Error> {
    if !threshold.is_finite() || !(0.0..=180.0).contains(&threshold) {
        return Err(Error::InvalidThreshold);
    }
    if !tolerance.is_finite() || tolerance < 0.0 {
        return Err(Error::InvalidTolerance);
    }
    Ok(())
}
fn evaluate(
    a: f64,
    b: f64,
    ua: Uncertainty,
    ub: Uncertainty,
    threshold: f64,
    tolerance: f64,
    policy: TrustPolicy,
) -> (f64, Option<f64>, Decision, Reason) {
    let distance = m2::circular_distance(a, b);
    let uncertainty = admitted(ua, policy)
        .zip(admitted(ub, policy))
        .and_then(|(a, b)| {
            let v = a + b + FP_ALLOWANCE;
            if policy.accept_conditional_floating_point && v.is_finite() {
                Some(v)
            } else {
                None
            }
        });
    match uncertainty {
        None => (
            distance,
            None,
            Decision::Abstain,
            Reason::UncertaintyNotAdmitted,
        ),
        Some(u) => {
            let d = m2::classify(distance, u, threshold, tolerance);
            let reason = if d != Decision::Abstain {
                Reason::Decided
            } else if u > tolerance {
                Reason::ExceedsTolerance
            } else {
                Reason::IntervalOverlapsThreshold
            };
            (distance, Some(u), d, reason)
        }
    }
}
fn angle<'a>(route: &Route, input: &'a Input, channel: usize) -> TrustedAngle<'a> {
    let x = (input.timestamp + 4.0 * channel as f64) % 16.0;
    let (value, error, producer) = match route.stage {
        Stage::Analytic => (
            180.0 + 90.0 * (TAU * x / 16.0).sin(),
            0.0,
            "periodic_analytic.v1",
        ),
        Stage::Table(n) => {
            let pos = x * n as f64 / 16.0;
            let i = pos.floor() as usize;
            let fraction = pos - i as f64;
            let h = TAU / n as f64;
            (
                route.values[i] + (route.values[i + 1] - route.values[i]) * fraction,
                90.0 * h * h / 8.0,
                "adaptive_linear_table.v1",
            )
        }
    };
    TrustedAngle {
        representation: Representation::LongitudeDegreesV1,
        frame: Frame::GeocentricEclipticOfDate,
        observation_id: &input.observation_id,
        timestamp: Some(input.timestamp),
        value_deg: value,
        uncertainty: Uncertainty::AnalyticBound {
            degrees: error,
            floating_point_allowance: FP_ALLOWANCE,
        },
        producer,
        channel: channel as u8,
        stage: Some(route.stage),
        origin: Origin::Engine,
        source_vector: None,
        source_uncertainty: None,
    }
}
pub fn execute<'a>(input: &'a Input, p: &Plan) -> Result<AdaptiveResult<'a>, Error> {
    if !input.timestamp.is_finite() || !(0.0..=16.0).contains(&input.timestamp) {
        return Err(Error::InvalidTimestamp);
    }
    if input.observation_id.is_empty() {
        return Err(Error::InvalidIdentity);
    }
    let mut attempts = [None; MAX_STAGES];
    let mut last = None;
    for (i, route) in p.routes.iter().take(p.config.budget).enumerate() {
        let sources = [angle(route, input, 0), angle(route, input, 1)];
        let (distance, u, decision, reason) = evaluate(
            sources[0].value_deg,
            sources[1].value_deg,
            sources[0].uncertainty,
            sources[1].uncertainty,
            p.config.threshold_deg,
            p.config.max_uncertainty_deg,
            p.config.trust,
        );
        attempts[i] = Some(Attempt {
            stage: route.stage,
            distance_deg: distance,
            uncertainty_deg: u,
            decision,
            reason,
        });
        last = Some((sources, i + 1, decision));
        if decision != Decision::Abstain {
            break;
        }
    }
    let (sources, attempts_used, decision) = last.expect("validated nonempty bounded route");
    Ok(AdaptiveResult {
        sources,
        attempts,
        attempts_used,
        budget_exhausted: decision == Decision::Abstain && attempts_used == p.config.budget,
        decision,
    })
}
pub fn execute_batch<'a>(
    inputs: &'a [Input],
    p: &Plan,
    output: &mut [Option<Result<AdaptiveResult<'a>, Error>>],
) -> Result<(), Error> {
    if inputs.len() != output.len() {
        return Err(Error::OutputLength);
    }
    for (input, slot) in inputs.iter().zip(output) {
        *slot = Some(execute(input, p));
    }
    Ok(())
}

#[derive(Clone, Copy, Debug, Serialize)]
pub struct Evaluation {
    pub distance_deg: f64,
    pub uncertainty_deg: Option<f64>,
    pub decision: Decision,
    pub reason: Reason,
}
fn compatible(
    a: Representation,
    b: Representation,
    fa: Frame,
    fb: Frame,
    ida: &str,
    idb: &str,
) -> Result<(), Error> {
    if ida.is_empty() || idb.is_empty() {
        return Err(Error::InvalidIdentity);
    }
    if a != b
        || fa != fb
        || ida != idb
        || !matches!(
            (a, fa),
            (
                Representation::LongitudeDegreesV1,
                Frame::GeocentricEclipticOfDate
            ) | (
                Representation::CartesianOrientationDegreesV1,
                Frame::CartesianXyCcwFromPositiveX
            )
        )
    {
        return Err(Error::IncompatibleContract);
    }
    Ok(())
}
pub fn evaluate_trusted(
    a: &TrustedAngle<'_>,
    b: &TrustedAngle<'_>,
    threshold: f64,
    tolerance: f64,
    policy: TrustPolicy,
) -> Result<Evaluation, Error> {
    check_threshold(threshold, tolerance)?;
    compatible(
        a.representation,
        b.representation,
        a.frame,
        b.frame,
        a.observation_id,
        b.observation_id,
    )?;
    if a.timestamp != b.timestamp {
        return Err(Error::IncompatibleContract);
    }
    let (distance_deg, mut uncertainty_deg, mut decision, mut reason) = evaluate(
        a.value_deg,
        b.value_deg,
        a.uncertainty,
        b.uncertainty,
        threshold,
        tolerance,
        policy,
    );
    if !policy.accept_external
        && (a.origin == Origin::ExternalInput || b.origin == Origin::ExternalInput)
    {
        uncertainty_deg = None;
        decision = Decision::Abstain;
        reason = Reason::UncertaintyNotAdmitted;
    }
    Ok(Evaluation {
        distance_deg,
        uncertainty_deg,
        decision,
        reason,
    })
}
pub fn evaluate_external(
    a: &ExternalAngle<'_>,
    b: &ExternalAngle<'_>,
    threshold: f64,
    tolerance: f64,
    policy: TrustPolicy,
) -> Result<Evaluation, Error> {
    check_threshold(threshold, tolerance)?;
    compatible(
        a.representation,
        b.representation,
        a.frame,
        b.frame,
        a.observation_id,
        b.observation_id,
    )?;
    if a.timestamp != b.timestamp || a.timestamp.is_some_and(|t| !t.is_finite()) {
        return Err(Error::IncompatibleContract);
    }
    if a.provenance.is_empty() || b.provenance.is_empty() {
        return Err(Error::InvalidIdentity);
    }
    if !valid_uncertainty(a.uncertainty) || !valid_uncertainty(b.uncertainty) {
        return Err(Error::InvalidValue);
    }
    if !a.value_deg.is_finite()
        || !b.value_deg.is_finite()
        || !(0.0..360.0).contains(&a.value_deg)
        || !(0.0..360.0).contains(&b.value_deg)
    {
        return Err(Error::InvalidValue);
    }
    let (distance_deg, mut uncertainty_deg, mut decision, mut reason) = evaluate(
        a.value_deg,
        b.value_deg,
        a.uncertainty,
        b.uncertainty,
        threshold,
        tolerance,
        policy,
    );
    if !policy.accept_external {
        uncertainty_deg = None;
        decision = Decision::Abstain;
        reason = Reason::UncertaintyNotAdmitted;
    }
    Ok(Evaluation {
        distance_deg,
        uncertainty_deg,
        decision,
        reason,
    })
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct VectorInput {
    pub x: f64,
    pub y: f64,
    pub frame: Frame,
    pub observation_id: String,
    pub timestamp: Option<f64>,
    /// Caller-supplied angular uncertainty of the vector direction in degrees.
    pub direction_uncertainty: Uncertainty,
}
/// Cartesian y-up orientation in radians for finite, nonzero coordinates.
pub fn cartesian_angle_rad(x: f64, y: f64) -> Option<f64> {
    if !x.is_finite() || !y.is_finite() || (x == 0.0 && y == 0.0) {
        None
    } else {
        Some(y.atan2(x))
    }
}
pub fn orientation(v: &VectorInput) -> Result<TrustedAngle<'_>, Error> {
    if v.observation_id.is_empty() {
        return Err(Error::InvalidIdentity);
    }
    if v.frame != Frame::CartesianXyCcwFromPositiveX {
        return Err(Error::IncompatibleContract);
    }
    if v.timestamp.is_some_and(|t| !t.is_finite()) {
        return Err(Error::InvalidTimestamp);
    }
    if !valid_uncertainty(v.direction_uncertainty) {
        return Err(Error::InvalidValue);
    }
    if !v.x.is_finite() || !v.y.is_finite() || (v.x == 0.0 && v.y == 0.0) {
        return Err(Error::InvalidVector);
    }
    let value = cartesian_angle_rad(v.x, v.y)
        .ok_or(Error::InvalidVector)?
        .to_degrees()
        .rem_euclid(360.0);
    // Tiny negative angles can round to 360 in rem_euclid.
    let value = if value == 360.0 { 0.0 } else { value };
    Ok(TrustedAngle {
        representation: Representation::CartesianOrientationDegreesV1,
        frame: v.frame,
        observation_id: &v.observation_id,
        timestamp: v.timestamp,
        value_deg: value,
        uncertainty: match v.direction_uncertainty {
            Uncertainty::AnalyticBound {
                degrees,
                floating_point_allowance,
            } => Uncertainty::AnalyticBound {
                degrees,
                floating_point_allowance: floating_point_allowance + FP_ALLOWANCE,
            },
            Uncertainty::EmpiricalEstimate { degrees } => Uncertainty::EmpiricalEstimate {
                degrees: degrees + FP_ALLOWANCE,
            },
            Uncertainty::Unknown => Uncertainty::Unknown,
        },
        producer: "cartesian_atan2.v1",
        channel: 0,
        stage: None,
        origin: Origin::ExternalInput,
        source_vector: Some([v.x, v.y]),
        source_uncertainty: Some(v.direction_uncertainty),
    })
}
pub fn synthetic_vectors(t: f64, id: &str) -> Result<[VectorInput; 2], Error> {
    synthetic_vectors_with_radii(t, id, [1.0, 1.0])
}
pub fn synthetic_vectors_with_radii(
    t: f64,
    id: &str,
    radii: [f64; 2],
) -> Result<[VectorInput; 2], Error> {
    synthetic_vectors_at_phases(t, id, [0.0, 1.0], radii)
}
/// Generate independently phased directions with caller-selected positive radii.
pub fn synthetic_vectors_at_phases(
    t: f64,
    id: &str,
    phases: [f64; 2],
    radii: [f64; 2],
) -> Result<[VectorInput; 2], Error> {
    if !t.is_finite() || !(0.0..=16.0).contains(&t) {
        return Err(Error::InvalidTimestamp);
    }
    if id.is_empty() {
        return Err(Error::InvalidIdentity);
    }
    if radii.iter().any(|r| !r.is_finite() || *r <= 0.0) {
        return Err(Error::InvalidVector);
    }
    if phases
        .iter()
        .any(|p| !p.is_finite() || !(0.0..16.0).contains(p))
    {
        return Err(Error::InvalidValue);
    }
    let make = |offset: f64, radius: f64| {
        let theta = TAU * (t + offset) / 16.0;
        VectorInput {
            x: radius * theta.cos(),
            y: radius * theta.sin(),
            frame: Frame::CartesianXyCcwFromPositiveX,
            observation_id: id.into(),
            timestamp: Some(t),
            direction_uncertainty: Uncertainty::AnalyticBound {
                degrees: 0.0,
                floating_point_allowance: 0.0,
            },
        }
    };
    Ok([make(phases[0], radii[0]), make(phases[1], radii[1])])
}
/// Third task: compare an orientation to a declared field-of-view centre.
pub fn field_of_view(
    v: &VectorInput,
    centre_deg: f64,
    half_width_deg: f64,
    tolerance: f64,
    policy: TrustPolicy,
) -> Result<Evaluation, Error> {
    if !centre_deg.is_finite() || !(0.0..360.0).contains(&centre_deg) {
        return Err(Error::InvalidValue);
    }
    let a = orientation(v)?;
    let b = TrustedAngle {
        representation: Representation::CartesianOrientationDegreesV1,
        frame: v.frame,
        observation_id: &v.observation_id,
        timestamp: v.timestamp,
        value_deg: centre_deg,
        uncertainty: Uncertainty::AnalyticBound {
            degrees: 0.0,
            floating_point_allowance: 0.0,
        },
        producer: "field_of_view_centre.v1",
        channel: 1,
        stage: None,
        origin: Origin::Configuration,
        source_vector: None,
        source_uncertainty: None,
    };
    evaluate_trusted(&a, &b, half_width_deg, tolerance, policy)
}
