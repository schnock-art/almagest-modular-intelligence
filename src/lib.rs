use serde::{Deserialize, Serialize};

pub const FRAME: &str = "geocentric_ecliptic_of_date";
pub const SOLVER: &str = "angular_separation.v1";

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

#[derive(Clone, Debug, PartialEq, Eq)]
struct Signature {
    kind: String,
    unit: String,
    frame: String,
}
impl From<&Observation> for Signature {
    fn from(v: &Observation) -> Self {
        Self {
            kind: v.kind.clone(),
            unit: v.unit.clone(),
            frame: v.frame.clone(),
        }
    }
}

#[derive(Clone, Debug, Serialize, PartialEq, Eq)]
pub struct PlanInput {
    port: String,
    adapter: Option<String>,
}
#[derive(Clone, Debug, Serialize)]
pub struct Plan {
    target: String,
    inputs: Vec<PlanInput>,
    #[serde(skip)]
    signatures: [Signature; 2],
    #[serde(skip)]
    registry: Registry,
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
                id: "turn_to_deg.v1".into(),
                from_unit: "turn".into(),
                to_unit: "deg".into(),
            }],
        }
    }
}

fn validate(v: &Observation, port: &str) -> Result<(), Error> {
    if v.kind != "longitude.v1" {
        return Err(error("kind_mismatch", Some(port), "longitude.v1", &v.kind));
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
    let limit = match v.unit.as_str() {
        "deg" => 360.0,
        "turn" => 1.0,
        _ => return Err(error("unit_mismatch", Some(port), "deg or turn", &v.unit)),
    };
    if !v.value.is_finite() || v.value < 0.0 || v.value >= limit {
        return Err(error(
            "invalid_value",
            Some(port),
            &format!("a finite value in [0, {limit})"),
            &v.value.to_string(),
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
pub fn plan(r: &Request, registry: &Registry) -> Result<Plan, Error> {
    validate_request(r)?;
    let mut inputs = Vec::new();
    for (port, value) in [("a", &r.inputs.a), ("b", &r.inputs.b)] {
        let adapter = if value.unit == "deg" {
            None
        } else {
            let matches: Vec<_> = registry
                .adapters
                .iter()
                .filter(|a| a.from_unit == value.unit && a.to_unit == "deg")
                .collect();
            match matches.as_slice() {
                [] => {
                    return Err(error(
                        "no_adapter",
                        Some(port),
                        "one applicable adapter",
                        "zero adapters",
                    ));
                }
                [a] if a.id == "turn_to_deg.v1" => Some(a.id.clone()),
                [a] => {
                    return Err(error(
                        "unknown_adapter",
                        Some(port),
                        "turn_to_deg.v1",
                        &a.id,
                    ));
                }
                _ => {
                    return Err(error(
                        "ambiguous_adapter",
                        Some(port),
                        "one applicable adapter",
                        "multiple adapters",
                    ));
                }
            }
        };
        inputs.push(PlanInput {
            port: port.into(),
            adapter,
        });
    }
    Ok(Plan {
        target: r.target.clone(),
        inputs,
        signatures: [(&r.inputs.a).into(), (&r.inputs.b).into()],
        registry: registry.clone(),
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
        || p.registry != *registry
        || p.signatures != [(&r.inputs.a).into(), (&r.inputs.b).into()]
    {
        return Err(error(
            "stale_plan",
            None,
            "the planned input descriptors and registry",
            "changed descriptors or registry",
        ));
    }
    let convert = |v: &Observation, entry: &PlanInput| -> Result<f64, Error> {
        let mut result = v.clone();
        if let Some(id) = &entry.adapter {
            if id != "turn_to_deg.v1" {
                return Err(error(
                    "unknown_adapter",
                    Some(&entry.port),
                    "turn_to_deg.v1",
                    id,
                ));
            }
            result.value *= 360.0;
            result.unit = "deg".into();
            // Rounding can produce 360 for a valid value just below one turn.
            if result.value == 360.0 {
                result.value = 360.0_f64.next_down();
            }
        }
        validate(&result, &entry.port)?;
        Ok(result.value)
    };
    let a = convert(&r.inputs.a, &p.inputs[0])?;
    let b = convert(&r.inputs.b, &p.inputs[1])?;
    let d = (a - b).abs();
    Ok(Distance {
        kind: "angular_distance.v1",
        unit: "deg",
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
