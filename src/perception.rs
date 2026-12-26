//! Sensor-independent observation contracts and the fixed M4 reasoning path.
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::time::Instant;

#[derive(Clone, Debug, Deserialize, Serialize, PartialEq)]
pub struct Calibration {
    pub identity: String,
    pub revision: u64,
    pub intrinsics: Option<String>,
    pub extrinsics: Option<String>,
}
#[derive(Clone, Debug, Deserialize, Serialize)]
pub struct Observation {
    pub id: String,
    pub device: Option<String>,
    pub stream: String,
    pub revision: u64,
    pub modality: String,
    pub representation: String,
    pub timestamp_ns: Option<u64>,
    pub clock: Option<String>,
    pub sequence: u64,
    pub frame: Option<String>,
    pub size: Option<[u32; 2]>,
    pub format: Option<String>,
    pub channels: Option<String>,
    pub precision: Option<String>,
    pub units: Option<String>,
    pub calibration: Option<Calibration>,
    pub uncertainty: Option<f64>,
    pub mask: Option<String>,
    pub valid: bool,
    pub acquisition_ns: Option<u64>,
    pub provenance: String,
    pub dropped: u64,
}
impl Observation {
    pub fn rgb(&self) -> Result<(), &'static str> {
        if !self.valid || self.id.is_empty() || self.stream.is_empty() {
            return Err("invalid_observation");
        }
        if self.modality != "rgb"
            || self.representation != "rgb.u8.v1"
            || self.channels.as_deref() != Some("RGB")
            || self.precision.as_deref() != Some("u8")
            || self.format.as_deref() != Some("RGB8")
            || self.size.is_none_or(|[w, h]| w == 0 || h == 0)
        {
            return Err("unsupported_representation");
        }
        Ok(())
    }
}
#[derive(Deserialize)]
pub struct Bundle {
    pub rgb: Observation,
    pub depth: Option<Observation>,
    pub max_skew_ns: u64,
}
impl Bundle {
    pub fn registered(&self) -> Result<(), &'static str> {
        self.rgb.rgb()?;
        let d = self.depth.as_ref().ok_or("missing_depth")?;
        if !d.valid || d.mask.as_deref() != Some("all_valid") {
            return Err("invalid_depth");
        }
        if d.modality != "depth"
            || d.representation != "metric.measured.v1"
            || d.units.as_deref() != Some("m")
        {
            return Err("metric_depth_required");
        }
        if self.rgb.clock.is_none() || self.rgb.clock != d.clock {
            return Err("different_clock");
        }
        if self
            .rgb
            .timestamp_ns
            .zip(d.timestamp_ns)
            .is_none_or(|(a, b)| a.abs_diff(b) > self.max_skew_ns)
        {
            return Err("unsynchronised");
        }
        if self.rgb.frame.is_none() || self.rgb.frame != d.frame || self.rgb.size != d.size {
            return Err("registration_required");
        }
        if self
            .rgb
            .calibration
            .as_ref()
            .is_none_or(|c| c.intrinsics.is_none() || c.extrinsics.is_none())
            || self.rgb.calibration != d.calibration
        {
            return Err("unknown_calibration");
        }
        Ok(())
    }
}
#[derive(Debug, Deserialize, Serialize, PartialEq, Clone)]
pub struct Representation {
    pub encoder: String,
    pub revision: String,
    pub layer: String,
    pub dimension: u32,
    pub normalisation: String,
    pub preprocessing: String,
    pub precision: String,
    pub domain: String,
}
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
pub struct Token {
    pub source: String,
    pub text: String,
    pub region: [u32; 4],
    pub confidence: f64,
}
#[derive(Debug, Serialize, PartialEq, Clone, Copy)]
pub enum Unit {
    C,
    F,
    V,
}
impl Unit {
    fn parse(u: &str) -> Option<Self> {
        match u.to_lowercase().as_str() {
            "c" | "celsius" => Some(Self::C),
            "f" | "fahrenheit" => Some(Self::F),
            "v" | "volts" => Some(Self::V),
            _ => None,
        }
    }
}
#[derive(Debug, Serialize, Clone, Copy)]
pub struct Measure {
    pub value: f64,
    pub error: f64,
    pub unit: Unit,
}
impl Measure {
    pub fn convert(self, to: Unit) -> Result<Self, &'static str> {
        if !self.value.is_finite()
            || !self.error.is_finite()
            || self.error < 0.
            || self.value.abs() > 1e9
        {
            return Err("invalid_number");
        }
        let (value, scale) = match (self.unit, to) {
            (Unit::C, Unit::F) => (self.value * 1.8 + 32., 1.8),
            (Unit::F, Unit::C) => ((self.value - 32.) / 1.8, 1. / 1.8),
            (a, b) if a == b => (self.value, 1.),
            _ => return Err("unit_mismatch"),
        };
        Ok(Self {
            value,
            error: self.error * scale,
            unit: to,
        })
    }
    pub fn difference(self, other: Self) -> Result<Self, &'static str> {
        let b = other.convert(self.unit)?;
        self.convert(self.unit)?;
        Ok(Self {
            value: self.value - b.value,
            error: self.error + b.error,
            unit: self.unit,
        })
    }
    pub fn ratio(self, other: Self) -> Result<[f64; 2], &'static str> {
        if self.unit != Unit::V {
            return Err("offset_scale_ratio");
        }
        self.convert(self.unit)?;
        let b = other.convert(self.unit)?;
        if b.value.abs() <= b.error {
            return Err("zero_interval");
        }
        let mut bounds = [f64::INFINITY, f64::NEG_INFINITY];
        for a in [self.value - self.error, self.value + self.error] {
            for d in [b.value - b.error, b.value + b.error] {
                bounds[0] = bounds[0].min(a / d);
                bounds[1] = bounds[1].max(a / d);
            }
        }
        Ok(bounds)
    }
    pub fn inside(self, lo: f64, hi: f64) -> bool {
        self.value - self.error >= lo && self.value + self.error <= hi
    }
    pub fn consistent(self, other: Self) -> Result<bool, &'static str> {
        let d = self.difference(other)?;
        Ok(d.value.abs() <= d.error)
    }
}
#[derive(Debug, Serialize, Clone, PartialEq)]
pub enum Op {
    List,
    Number,
    Reading,
    Higher,
    Difference,
    Above,
    Below,
}
#[derive(Debug, Serialize, Clone)]
pub struct Task {
    pub original: String,
    pub operation: Op,
    pub target: Option<String>,
    pub threshold: Option<Measure>,
    pub attribute: String,
    pub temporal: String,
}
fn number(s: &str) -> Option<f64> {
    let digits = s.strip_prefix('-').unwrap_or(s);
    if digits.is_empty()
        || digits.starts_with('.')
        || digits.ends_with('.')
        || !digits.bytes().all(|b| b.is_ascii_digit() || b == b'.')
    {
        return None;
    }
    s.parse::<f64>().ok().filter(|n| n.abs() <= 1e6)
}
pub fn parse(q: &str) -> Result<Task, &'static str> {
    let text = q.trim().trim_end_matches('?').to_ascii_lowercase();
    let words: Vec<_> = text.split_whitespace().collect();
    let mut t = Task {
        original: q.into(),
        operation: Op::List,
        target: None,
        threshold: None,
        attribute: "reading".into(),
        temporal: "current observation".into(),
    };
    let mut target = None;
    use Op::*;
    t.operation = match words.as_slice() {
        ["what", "instruments", "are", "visible"] => List,
        ["what", "number", "is", "visible"] => Number,
        ["which", "instrument", "has", "the", "higher", "reading"] => Higher,
        [
            "what",
            "is",
            "the",
            "difference",
            "between",
            "these",
            "two",
            "readings",
        ]
        | [
            "what",
            "is",
            "the",
            "difference",
            "between",
            "the",
            "readings",
        ]
        | ["difference"] => Difference,
        ["what", "is", "the", "reading", "of", "instrument", a]
        | ["read", a]
        | ["read", "instrument", a] => {
            target = Some(*a);
            Reading
        }
        _ => {
            let mut w = words.as_slice();
            if let ["is", "the", "temperature", "of", rest @ ..] = w {
                t.attribute = "temperature".into();
                w = rest;
            } else if let ["is", rest @ ..] = w {
                w = rest;
            }
            if let ["instrument", rest @ ..] = w {
                w = rest;
            }
            let [a, op, n, tail @ ..] = w else {
                return Err("incomplete_instruction");
            };
            let unit = match tail {
                [u] | ["degrees", u] => Unit::parse(u),
                _ => None,
            }
            .ok_or("unsupported_unit_or_ambiguity")?;
            if t.attribute == "temperature" && unit == Unit::V {
                return Err("unit_mismatch");
            }
            target = Some(*a);
            t.threshold = Some(Measure {
                value: number(n).ok_or("invalid_threshold")?,
                unit,
                error: 0.,
            });
            match *op {
                "above" | ">" => Above,
                "below" | "<" => Below,
                _ => return Err("unsupported_operation"),
            }
        }
    };
    if let Some(a) = target {
        if a.len() != 1 || !a.as_bytes()[0].is_ascii_alphabetic() {
            return Err("ambiguous_target");
        }
        t.target = Some(a.to_ascii_uppercase());
    }
    Ok(t)
}
#[derive(Serialize)]
pub struct Reading {
    pub instrument: String,
    pub measure: Measure,
    pub token: Token,
}
pub fn decode(token: &Token, floor: f64) -> Result<Reading, &'static str> {
    if !(floor..=100.).contains(&token.confidence) {
        return Err("low_ocr_score");
    }
    let w: Vec<_> = token.text.split_whitespace().collect();
    let [a, n, u] = w.as_slice() else {
        return Err("malformed_reading");
    };
    if a.len() != 1 || !a.as_bytes()[0].is_ascii_uppercase() {
        return Err("invalid_label");
    }
    let unit = Unit::parse(u).ok_or("unknown_unit")?;
    let value = number(n).ok_or("invalid_value")?;
    let digits = n.split_once('.').map_or(0, |(_, tail)| tail.len());
    if digits > 6 {
        return Err("unsupported_precision");
    }
    let measure = Measure {
        unit,
        value,
        error: 0.5 * 10f64.powi(-(digits as i32)),
    };
    if !measure.inside(-10000., 10000.) {
        return Err("outside_domain");
    }
    Ok(Reading {
        instrument: a.to_string(),
        measure,
        token: token.clone(),
    })
}
fn answer(t: &Task, r: &[Reading]) -> Result<Value, &'static str> {
    use Op::*;
    if r.is_empty() {
        return Err("no_valid_readings");
    }
    if r.iter()
        .enumerate()
        .any(|(i, a)| r[..i].iter().any(|b| b.instrument == a.instrument))
    {
        return Err("conflicting_labels");
    }
    if t.operation == List {
        return Ok(json!(r.iter().map(|v| &v.instrument).collect::<Vec<_>>()));
    }
    if t.operation == Number {
        return if r.len() == 1 {
            Ok(json!(r[0].measure))
        } else {
            Err("ambiguous_number")
        };
    }
    if matches!(t.operation, Higher | Difference) {
        let [a, b] = r else {
            return Err("need_two_readings");
        };
        let d = a.measure.difference(b.measure)?;
        if t.operation == Difference {
            return Ok(json!({"order":[a.instrument,b.instrument],"difference":d}));
        }
        if d.value.abs() <= d.error {
            return Err("overlapping_intervals");
        }
        return Ok(json!(if d.value > 0. {
            &a.instrument
        } else {
            &b.instrument
        }));
    }
    let reading = r
        .iter()
        .find(|v| Some(&v.instrument) == t.target.as_ref())
        .ok_or("missing_target")?;
    if let Some(limit) = t.threshold {
        let d = reading.measure.difference(limit)?;
        if d.value.abs() <= d.error {
            return Err("uncertain_threshold");
        }
        return Ok(json!(if t.operation == Above {
            d.value > 0.
        } else {
            d.value < 0.
        }));
    }
    Ok(json!(reading.measure))
}
#[derive(Deserialize)]
pub struct Request {
    pub observation: Observation,
    pub question: String,
    pub tokens: Vec<Token>,
    pub module: String,
    pub representation: Representation,
    #[serde(default)]
    pub stale: bool,
    #[serde(default)]
    pub plan_only: bool,
    #[serde(default)]
    pub reuse: bool,
}
#[derive(Default)]
pub struct Planner {
    last: Option<(String, Task)>,
}
impl Planner {
    pub fn process(&mut self, r: Request) -> Value {
        let mut readings = vec![];
        let mut issues = vec![];
        let mut task = None;
        let mut cached = false;
        let mut plan_ns = 0u64;
        let start = Instant::now();
        let result = (|| -> Result<Value, &'static str> {
            let o = &r.observation;
            o.rgb()?;
            let rep = &r.representation;
            if rep.layer != "single_line"
                || rep.dimension != 1
                || rep.precision != "utf8"
                || rep.normalisation != "none"
                || rep.domain != "two-row-panel.v1"
                || !matches!(rep.preprocessing.as_str(), "gray" | "otsu")
                || rep.encoder.is_empty()
                || rep.revision.is_empty()
            {
                return Err("incompatible_tokens");
            }
            if r.stale {
                return Err("stale_observation");
            }
            if !["typed", "fixed", "binary", "adaptive", "oracle"].contains(&r.module.as_str()) {
                return Err("unknown_module");
            }
            let key = json!([
                o.stream,
                o.revision,
                o.representation,
                o.size,
                o.calibration,
                r.module,
                r.representation,
                r.question
            ])
            .to_string();
            let parsed = if r.reuse
                && let Some((old, t)) = &self.last
                && old == &key
            {
                cached = true;
                t.clone()
            } else {
                let t = parse(&r.question)?;
                if r.reuse {
                    self.last = Some((key, t.clone()));
                }
                t
            };
            task = Some(parsed.clone());
            plan_ns = start.elapsed().as_nanos() as u64;
            if r.plan_only {
                return Ok(Value::Null);
            }
            let [w, h] = o.size.unwrap();
            for token in &r.tokens {
                if token.source != o.id {
                    return Err("frame_mismatch");
                }
                let [x, y, bw, bh] = token.region;
                if bw == 0 || bh == 0 || x.saturating_add(bw) > w || y.saturating_add(bh) > h {
                    return Err("invalid_region");
                }
                match decode(token, if r.module == "fixed" { 0. } else { 50. }) {
                    Ok(reading) => readings.push(reading),
                    Err(e) => issues.push(e),
                }
            }
            if !issues.is_empty()
                && !(parsed.operation == Op::Number
                    && r.tokens
                        .iter()
                        .all(|t| t.text.is_empty() || decode(t, 50.).is_ok()))
                && (!matches!(parsed.operation, Op::Reading | Op::Above | Op::Below)
                    || r.tokens.iter().any(|t| {
                        t.text.split_whitespace().next() == parsed.target.as_deref()
                            && decode(t, if r.module == "fixed" { 0. } else { 50. }).is_err()
                    }))
            {
                return Err("incomplete_scene");
            }
            answer(&parsed, &readings)
        })();
        let ns = start.elapsed().as_nanos() as u64;
        json!({"source":r.observation.id,"timestamp_ns":r.observation.timestamp_ns,"instruction":r.question,"task":task,"plan":["rgb.u8.v1","gray.u8.v1",r.module,"ocr.line.v1","quantity.interval.v1","decision.v1"],"cached":cached,"issues":issues,"readings":readings,"answer":result.as_ref().ok(),"refusal":result.as_ref().err(),"planning_ns":plan_ns,"reasoning_ns":ns-plan_ns})
    }
}
pub fn rpc(planner: &mut Planner, v: Value) -> Result<Value, serde_json::Error> {
    if let Some(data) = v.get("bundle") {
        let b: Bundle = serde_json::from_value(data.clone())?;
        return Ok(json!({"rgb":b.rgb.rgb().err(),"fusion":b.registered().err()}));
    }
    if let Some(data) = v.get("compare") {
        let [a, b]: [Representation; 2] = serde_json::from_value(data.clone())?;
        return Ok(json!({"compatible":a==b}));
    }
    Ok(planner.process(serde_json::from_value(v)?))
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn intervals() {
        let c = Measure {
            unit: Unit::C,
            value: 25.,
            error: 0.5,
        };
        let f = c.convert(Unit::F).unwrap();
        assert_eq!(f.value, 77.);
        assert!(c.consistent(f).unwrap());
        assert!(c.convert(Unit::V).is_err());
        assert!(c.ratio(c).is_err());
        let v = Measure { unit: Unit::V, ..c };
        assert!(v.ratio(Measure { value: 0., ..v }).is_err());
        assert!(v.ratio(v).unwrap()[0] < 1.);
        assert!(!v.inside(25., 26.));
    }
    #[test]
    fn grammar() {
        assert!(parse("Is the temperature of instrument B above 25 degrees Celsius?").is_ok());
        assert!(parse("Is A or B above 10 C?").is_err());
        assert!(parse("B above NaN C").is_err());
        let t = parse("B above 25 C").unwrap();
        let mut v = Token {
            source: "s".into(),
            confidence: 80.,
            region: [0, 0, 1, 1],
            text: "B 25.0 C".into(),
        };
        assert_eq!(
            answer(&t, &[decode(&v, 50.).unwrap()]),
            Err("uncertain_threshold")
        );
        v.text = "B --5 C".into();
        assert!(decode(&v, 0.).is_err());
    }
}
