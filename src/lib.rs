use serde::{Deserialize, Serialize};
pub mod abstraction;
pub mod consolidation;
pub mod experience;
pub mod m2;
pub mod m21;
pub mod m3;
pub mod m301;
pub mod m311;
pub mod m31_data;
pub mod m31_model;
pub mod reuse;
pub mod semantic;

/// Versioned representation identities used for compatibility, independently of display text.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Representation {
    SyntheticTimestampV1,
    LongitudeTurnsV1,
    LongitudeDegreesV1,
    LongitudePairDegreesV1,
    AngularDistanceDegreesV1,
    AngularDistanceWithUncertaintyV1,
    ThresholdDecisionV1,
    CartesianVector2V1,
    CartesianOrientationDegreesV1,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Quantity {
    SyntheticTimestamp,
    Longitude,
    AngularDistance,
    Decision,
    CartesianVector,
    CartesianOrientation,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Unit {
    SyntheticTime,
    Degrees,
    Turns,
    Dimensionless,
    None,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum FrameContract {
    None,
    GeocentricEclipticOfDate,
    CartesianXyCcwFromPositiveX,
    Inherited,
}
#[derive(Clone, Copy, Debug, Serialize)]
pub struct RepresentationDescriptor {
    pub id: Representation,
    pub version: u8,
    pub quantity: Quantity,
    pub unit: Unit,
    pub frame: FrameContract,
    pub arity: u8,
    pub requires_uncertainty: bool,
}
impl Representation {
    pub fn descriptor(self) -> RepresentationDescriptor {
        use FrameContract as F;
        use Quantity as Q;
        use Representation as R;
        use Unit as U;
        let (quantity, unit, frame, arity, requires_uncertainty) = match self {
            R::SyntheticTimestampV1 => (Q::SyntheticTimestamp, U::SyntheticTime, F::None, 1, false),
            R::LongitudeTurnsV1 => (
                Q::Longitude,
                U::Turns,
                F::GeocentricEclipticOfDate,
                1,
                false,
            ),
            R::LongitudeDegreesV1 => (
                Q::Longitude,
                U::Degrees,
                F::GeocentricEclipticOfDate,
                1,
                false,
            ),
            R::LongitudePairDegreesV1 => (
                Q::Longitude,
                U::Degrees,
                F::GeocentricEclipticOfDate,
                2,
                false,
            ),
            R::AngularDistanceDegreesV1 => (Q::AngularDistance, U::Degrees, F::Inherited, 1, false),
            R::AngularDistanceWithUncertaintyV1 => {
                (Q::AngularDistance, U::Degrees, F::Inherited, 1, true)
            }
            R::ThresholdDecisionV1 => (Q::Decision, U::None, F::None, 1, false),
            R::CartesianVector2V1 => (
                Q::CartesianVector,
                U::Dimensionless,
                F::CartesianXyCcwFromPositiveX,
                2,
                false,
            ),
            R::CartesianOrientationDegreesV1 => (
                Q::CartesianOrientation,
                U::Degrees,
                F::CartesianXyCcwFromPositiveX,
                1,
                false,
            ),
        };
        RepresentationDescriptor {
            id: self,
            version: 1,
            quantity,
            unit,
            frame,
            arity,
            requires_uncertainty,
        }
    }
}

pub const FRAME: &str = "geocentric_ecliptic_of_date";
pub const SOLVER: &str = "angular_separation.v1";
const LONGITUDE: &str = "longitude.v1";
const DISTANCE: &str = "angular_distance.v1";
const DEGREES: &str = "deg";
const TURNS: &str = "turn";
const ADAPTER: &str = "turn_to_deg.v1";

/// Descriptions of the bounded catalog used by the planner and executor.
pub fn module_descriptions() -> serde_json::Value {
    let contracts = [
        Representation::SyntheticTimestampV1,
        Representation::LongitudeTurnsV1,
        Representation::LongitudeDegreesV1,
        Representation::LongitudePairDegreesV1,
        Representation::AngularDistanceDegreesV1,
        Representation::AngularDistanceWithUncertaintyV1,
        Representation::ThresholdDecisionV1,
        Representation::CartesianVector2V1,
        Representation::CartesianOrientationDegreesV1,
    ]
    .map(Representation::descriptor);
    serde_json::json!({"contracts":contracts,"capabilities":m2::Registry::default().descriptions(),"m21_capabilities":m21::descriptions(),"modules":[
        {"id":SOLVER,"inputs":{"a":{"kind":LONGITUDE,"unit":DEGREES,"frame":FRAME},"b":{"kind":LONGITUDE,"unit":DEGREES,"frame":FRAME}},"output":{"kind":DISTANCE,"unit":DEGREES},"cross_input":"nonempty identical time"},
        {"id":ADAPTER,"input":{"kind":LONGITUDE,"unit":TURNS,"frame":FRAME},"output":{"kind":LONGITUDE,"unit":DEGREES,"frame":FRAME},"preserves":["kind","frame","time"]}
    ]})
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Observation {
    pub kind: String,
    pub unit: String,
    pub frame: String,
    pub time: String,
    pub value: f64,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Inputs {
    pub a: Observation,
    pub b: Observation,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Request {
    pub schema: String,
    pub target: String,
    pub inputs: Inputs,
}

#[derive(Clone, Debug, Serialize)]
pub struct Error {
    pub code: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub port: Option<String>,
    pub message: String,
}

fn error(code: &str, port: Option<&str>, expected: &str, received: &str) -> Error {
    Error {
        code: code.into(),
        port: port.map(str::to_owned),
        message: format!("Expected {expected}, received {received}."),
    }
}

#[derive(Clone, Debug, Serialize, PartialEq, Eq)]
pub struct PlanInput {
    port: &'static str,
    adapter: Option<&'static str>,
}
#[derive(Clone, Debug, Serialize)]
pub struct Plan {
    target: &'static str,
    inputs: [PlanInput; 2],
    #[serde(skip)]
    representations: [Representation; 2],
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
pub struct Adapter {
    pub id: String,
    pub from_unit: String,
    pub to_unit: String,
}
#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
pub struct Registry {
    pub adapters: Vec<Adapter>,
}
impl Default for Registry {
    fn default() -> Self {
        Self {
            adapters: vec![Adapter {
                id: ADAPTER.into(),
                from_unit: TURNS.into(),
                to_unit: DEGREES.into(),
            }],
        }
    }
}

fn validate(v: &Observation, port: &str) -> Result<(), Error> {
    if v.kind != LONGITUDE {
        return Err(error("kind_mismatch", Some(port), LONGITUDE, &v.kind));
    }
    if v.frame != FRAME {
        return Err(error("frame_mismatch", Some(port), FRAME, &v.frame));
    }
    if v.time.is_empty() {
        return Err(error(
            "invalid_time",
            Some(port),
            "a nonempty time",
            "an empty time",
        ));
    }
    validate_value(v.value, &v.unit, port)
}
fn validate_value(value: f64, unit: &str, port: &str) -> Result<(), Error> {
    let limit = match unit {
        DEGREES => 360.0,
        TURNS => 1.0,
        _ => return Err(error("unit_mismatch", Some(port), "deg or turn", unit)),
    };
    if !value.is_finite() || value < 0.0 || value >= limit {
        return Err(error(
            "invalid_value",
            Some(port),
            &format!("a finite value in [0, {limit})"),
            &value.to_string(),
        ));
    }
    Ok(())
}
fn validate_request(r: &Request) -> Result<(), Error> {
    if r.schema != "ami.request.v1" {
        return Err(error(
            "schema_mismatch",
            Some("schema"),
            "ami.request.v1",
            &r.schema,
        ));
    }
    if r.target != SOLVER {
        return Err(error("unknown_target", Some("target"), SOLVER, &r.target));
    }
    validate(&r.inputs.a, "a")?;
    validate(&r.inputs.b, "b")?;
    if r.inputs.a.time != r.inputs.b.time {
        return Err(error(
            "time_mismatch",
            Some("b"),
            &r.inputs.a.time,
            &r.inputs.b.time,
        ));
    }
    Ok(())
}
fn longitude_representation(unit: &str) -> Option<Representation> {
    match unit {
        DEGREES => Some(Representation::LongitudeDegreesV1),
        TURNS => Some(Representation::LongitudeTurnsV1),
        _ => None,
    }
}
fn route(unit: &str, port: &str, registry: &Registry) -> Result<Option<&'static str>, Error> {
    let representation = longitude_representation(unit);
    if representation == Some(Representation::LongitudeDegreesV1) {
        return Ok(None);
    }
    let mut matches = registry.adapters.iter().filter(|a| {
        longitude_representation(&a.from_unit) == representation
            && longitude_representation(&a.to_unit) == Some(Representation::LongitudeDegreesV1)
    });
    let first = matches.next();
    if matches.next().is_some() {
        return Err(error(
            "ambiguous_adapter",
            Some(port),
            "one applicable adapter",
            "multiple adapters",
        ));
    }
    match first {
        None => Err(error(
            "no_adapter",
            Some(port),
            "one applicable adapter",
            "zero adapters",
        )),
        Some(a) if a.id == ADAPTER => Ok(Some(ADAPTER)),
        Some(a) => Err(error("unknown_adapter", Some(port), ADAPTER, &a.id)),
    }
}

pub fn plan(r: &Request, registry: &Registry) -> Result<Plan, Error> {
    validate_request(r)?;
    let entry = |port, value: &Observation| -> Result<PlanInput, Error> {
        Ok(PlanInput {
            port,
            adapter: route(&value.unit, port, registry)?,
        })
    };
    Ok(Plan {
        target: SOLVER,
        inputs: [entry("a", &r.inputs.a)?, entry("b", &r.inputs.b)?],
        representations: [
            longitude_representation(&r.inputs.a.unit).expect("validated unit"),
            longitude_representation(&r.inputs.b.unit).expect("validated unit"),
        ],
    })
}

#[derive(Debug, Serialize)]
pub struct Distance {
    pub kind: &'static str,
    pub unit: &'static str,
    pub value: f64,
}
#[derive(Debug, Serialize)]
pub struct Run {
    pub plan: Plan,
    pub result: Distance,
}
pub fn execute(r: &Request, p: &Plan, registry: &Registry) -> Result<Distance, Error> {
    validate_request(r)?;
    if p.target != r.target
        || p.representations.map(Some)
            != [
                longitude_representation(&r.inputs.a.unit),
                longitude_representation(&r.inputs.b.unit),
            ]
        || route(&r.inputs.a.unit, "a", registry).ok() != Some(p.inputs[0].adapter)
        || route(&r.inputs.b.unit, "b", registry).ok() != Some(p.inputs[1].adapter)
    {
        return Err(error(
            "stale_plan",
            None,
            "the planned input descriptors and registry",
            "changed descriptors or registry",
        ));
    }
    let convert = |v: &Observation, entry: &PlanInput| -> Result<f64, Error> {
        let value = match entry.adapter {
            Some(ADAPTER) => v.value * 360.0,
            None => v.value,
            Some(id) => return Err(error("unknown_adapter", Some(entry.port), ADAPTER, id)),
        };
        validate_value(value, DEGREES, entry.port)?;
        Ok(value)
    };
    let a = convert(&r.inputs.a, &p.inputs[0])?;
    let b = convert(&r.inputs.b, &p.inputs[1])?;
    let d = (a - b).abs();
    Ok(Distance {
        kind: DISTANCE,
        unit: DEGREES,
        value: d.min(360.0 - d),
    })
}
pub fn run(r: &Request, registry: &Registry) -> Result<Run, Error> {
    let p = plan(r, registry)?;
    let result = execute(r, &p, registry)?;
    Ok(Run { plan: p, result })
}

#[derive(Debug, PartialEq, Eq)]
pub struct SemanticDescriptor {
    pub space_id: String,
    pub dimensions: usize,
}
pub fn semantic_compatible(a: &SemanticDescriptor, b: &SemanticDescriptor) -> bool {
    a == b
}

pub fn parse_request(s: &str) -> Result<Request, Error> {
    serde_json::from_str(s).map_err(|e| Error {
        code: "invalid_json".into(),
        port: None,
        message: format!(
            "Expected a valid request with all required fields and no unknown fields; received {e}."
        ),
    })
}
pub mod m32;
pub mod registry;
pub mod shortcut;

pub mod a1;
pub mod a2;
pub mod foundations;
pub mod memory;
pub mod perception;
pub mod transfer;
