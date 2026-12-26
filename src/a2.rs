//! A2: checked M4 two-row evidence and reusable A1 composition.
use crate::{
    a1::{self, Bounds, Op, Space, Truth, Unit, Value},
    perception as m4,
};
use serde::{Deserialize, Serialize};
use serde_json::{Value as Json, json};

#[derive(Debug, Clone, Copy, Deserialize, Serialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum Task {
    Selected,
    Warmer,
    Joint,
}
pub const TASKS: [Task; 3] = [Task::Selected, Task::Warmer, Task::Joint];
#[derive(Debug, Clone, Copy, Deserialize, Serialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum Route {
    Fixed,
    Fresh,
    Reuse,
    Text,
}
#[derive(Debug, Clone, Deserialize, Serialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Context {
    pub stream: String,
    pub device: Option<String>,
    pub revision: u64,
    pub frame: String,
    pub size: [u32; 2],
    pub clock: Option<String>,
}
#[derive(Debug, Clone, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Expected {
    pub context: Context,
    pub id: String,
    pub sequence: u64,
    pub timestamp_ns: Option<u64>,
    pub crop: [u32; 4],
}
#[derive(Debug, Clone, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Region {
    pub id: String,
    pub parent: String,
    pub frame: String,
    pub revision: u64,
    pub rect: [u32; 4],
    pub to_parent: [[i64; 3]; 2],
}
#[derive(Debug, Clone, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Input {
    pub schema: String,
    pub endpoint: String,
    pub expected: Expected,
    pub observation: m4::Observation,
    pub region: Region,
    pub representation: m4::Representation,
    pub tokens: Vec<m4::Token>,
}
#[derive(Debug, Clone, Copy, Serialize, PartialEq, Eq)]
pub struct Error {
    pub kind: &'static str,
    pub reason: &'static str,
}
pub type Result<T> = std::result::Result<T, Error>;
fn err(kind: &'static str, reason: &'static str) -> Error {
    Error { kind, reason }
}
fn bad(reason: &'static str) -> Error {
    err("incompatible", reason)
}
fn invalid(reason: &'static str) -> Error {
    err("invalid", reason)
}
fn failed(_: a1::Error) -> Error {
    err("failed", "a1_execution")
}
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
pub struct Row {
    pub bounds: Bounds,
    pub lo: [i64; 2],
    pub hi: [i64; 2],
    pub token: usize,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
pub struct Facts {
    pub a: Option<Row>,
    pub b: Row,
    pub delta: Option<Bounds>,
}

fn descriptor(r: &Input) -> Result<()> {
    let p = &r.representation;
    if r.schema != "ami.a2.v1"
        || r.endpoint != "m4.rows.v1"
        || p.encoder != "tesseract-tesseract 5.5.4"
        || p.revision != "7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2"
        || p.layer != "single_line"
        || p.dimension != 1
        || p.normalisation != "none"
        || p.preprocessing != "gray"
        || p.precision != "utf8"
        || p.domain != "two-row-panel.v1"
    {
        return Err(bad("endpoint_or_representation"));
    }
    Ok(())
}
fn validate(r: &Input) -> Result<()> {
    descriptor(r)?;
    let (s, c, e, g) = (&r.observation, &r.expected.context, &r.expected, &r.region);
    s.rgb().map_err(invalid)?;
    if s.id != e.id
        || s.sequence != e.sequence
        || s.timestamp_ns != e.timestamp_ns
        || s.stream != c.stream
        || s.device != c.device
        || s.clock != c.clock
        || s.revision != c.revision
        || s.frame.as_ref() != Some(&c.frame)
        || s.size != Some(c.size)
        || s.clock.is_some() != s.timestamp_ns.is_some()
        || c.clock.as_ref().is_some_and(|x| x.trim().is_empty())
        || s.provenance != s.stream.split('/').next().unwrap_or_default()
        || c.frame != format!("{}.pixels", s.stream)
        || s.id.len() > 128
        || !s
            .id
            .strip_prefix(&format!("{}/{}/{}/", s.stream, s.revision, s.sequence))
            .is_some_and(|x| x.len() == 32 && x.bytes().all(|b| b.is_ascii_hexdigit()))
    {
        return Err(bad("capture_context"));
    }
    if s.calibration.is_some() || s.mask.is_some() || s.units.is_some() || s.uncertainty.is_some() {
        return Err(bad("unsupported_calibration_or_metadata"));
    }
    let [x, y, w, h] = g.rect;
    if g.parent != s.id
        || g.revision != s.revision
        || g.frame != c.frame
        || g.rect != e.crop
        || g.id != format!("{}/crop/{x}/{y}/{w}/{h}", s.id)
    {
        return Err(bad("region_binding"));
    }
    if g.to_parent != [[1, 0, x as i64], [0, 1, y as i64]] {
        return Err(bad("unsupported_transform"));
    }
    if w < 2
        || h < 2
        || h % 2 != 0
        || x.checked_add(w).is_none_or(|u| u > c.size[0])
        || y.checked_add(h).is_none_or(|u| u > c.size[1])
    {
        return Err(invalid("crop_bounds"));
    }
    Ok(())
}
// Parse signed decimals at micro-C resolution. Work in half-micro units
// so even the sixth decimal's half-step stays exact.
fn decimal(n: &str) -> Result<Bounds> {
    let digits = n.trim_start_matches('-');
    let (whole, frac) = digits.split_once('.').unwrap_or((digits, ""));
    let scale = 10i64.pow(6 - frac.len() as u32);
    let num = |s: &str| s.parse::<i64>().map_err(|_| invalid("decimal"));
    let magnitude = num(whole)? * 1_000_000
        + if frac.is_empty() {
            0
        } else {
            num(frac)? * scale
        };
    let centre = if n.starts_with('-') {
        -2 * magnitude
    } else {
        2 * magnitude
    };
    Ok(Bounds {
        lo: (centre - scale).div_euclid(2000),
        hi: -(-centre - scale).div_euclid(2000),
    })
}
pub fn adapt(r: &Input, task: Task) -> Result<Facts> {
    validate(r)?;
    if r.tokens.len() > 2 {
        return Err(err("refused", "too_many_rows"));
    }
    let [x, y, w, h] = r.region.rect;
    let mut rows: [Option<Row>; 2] = [None, None];
    let mut occupied = [false; 2];
    for (i, t) in r.tokens.iter().enumerate() {
        if t.source != r.region.id {
            return Err(bad("token_source"));
        }
        let [left, top, width, height] = t.region;
        if left != 0 || width != w || height != h / 2 || !(top == 0 || top == h / 2) {
            return Err(bad("row_geometry"));
        }
        if !t.confidence.is_finite() || !(0.0..=100.0).contains(&t.confidence) || t.text.len() > 64
        {
            return Err(invalid("token"));
        }
        if t.text.trim().is_empty() {
            return Err(err("insufficient", "missing_reading"));
        }
        let decoded = m4::decode(t, 50.).map_err(|why| match why {
            "low_ocr_score" => err("refused", why),
            "unknown_unit" => bad(why),
            _ => invalid(why),
        })?;
        if decoded.measure.unit != m4::Unit::C {
            return Err(bad("unit"));
        }
        let k = match decoded.instrument.as_str() {
            "A" => 0,
            "B" => 1,
            _ => return Err(bad("label")),
        };
        let bounds = decimal(t.text.split_whitespace().nth(1).ok_or(invalid("decimal"))?)?;
        if let Some(old) = rows[k] {
            return Err(err(
                "refused",
                if old.bounds == bounds {
                    "duplicate_label"
                } else {
                    "conflicting_readings"
                },
            ));
        }
        if std::mem::replace(&mut occupied[usize::from(top != 0)], true) {
            return Err(err("refused", "duplicate_region"));
        }
        rows[k] = Some(Row {
            bounds,
            lo: [x as i64, (y + top) as i64],
            hi: [(x + w - 1) as i64, (y + top + height - 1) as i64],
            token: i,
        });
    }
    let [a, b] = rows;
    let b = b.ok_or(err("insufficient", "missing_b"))?;
    if task != Task::Selected && a.is_none() {
        return Err(err("insufficient", "missing_a"));
    }
    let delta = a.map(|a| Bounds {
        lo: b.bounds.lo - a.bounds.hi,
        hi: b.bounds.hi - a.bounds.lo,
    });
    Ok(Facts { a, b, delta })
}

fn exact(n: i64) -> Bounds {
    Bounds { lo: n, hi: n }
}
fn slots(task: Task, f: Facts) -> Result<([(usize, Value); 6], usize)> {
    let mut s = [(0, Value::Truth(Truth::Unknown)); 6];
    let mut n = 0;
    let mut put = |i, v| {
        s[n] = (i, v);
        n += 1;
    };
    if task != Task::Warmer {
        put(1, Value::Point(f.b.lo));
        put(2, Value::Point(f.b.hi));
        put(6, Value::Interval(Some(f.b.bounds)));
    }
    if task != Task::Selected {
        put(
            if task == Task::Joint { 10 } else { 0 },
            Value::Interval(Some(f.delta.ok_or(invalid("delta"))?)),
        );
    }
    if task == Task::Joint {
        let a = f.a.ok_or(invalid("a"))?;
        put(13, Value::Interval(Some(a.bounds)));
        put(16, Value::Interval(Some(exact(f.b.lo[1] - a.hi[1]))));
    }
    Ok((s, n))
}

fn program(task: Task) -> a1::Request {
    let mut steps = Vec::with_capacity(22);
    let space = Space {
        frame: 0,
        unit: Unit::Pixel,
    };
    let lit = |unit, v| Op::Interval {
        unit,
        bounds: Some(exact(v)),
    };
    if task != Task::Warmer {
        steps.extend([
            Op::Region {
                space,
                lo: [0, 200],
                hi: [815, 415],
            },
            Op::Point { space, xy: [0, 0] },
            Op::Point { space, xy: [0, 0] },
            Op::Contains {
                region: 0,
                point: 1,
            },
            Op::Contains {
                region: 0,
                point: 2,
            },
            Op::And { a: 3, b: 4 },
            lit(Unit::MilliC, 0),
            lit(Unit::MilliC, 25000),
            Op::Above { a: 6, b: 7 },
            Op::And { a: 5, b: 8 },
        ]);
    }
    if task != Task::Selected {
        let a = steps.len();
        steps.extend([
            lit(Unit::MilliC, 0),
            lit(Unit::MilliC, 9999),
            Op::Above { a, b: a + 1 },
        ]);
    }
    if task == Task::Joint {
        steps.extend([
            lit(Unit::MilliC, 0),
            lit(Unit::MilliC, 0),
            Op::Above { a: 13, b: 14 },
            lit(Unit::Pixel, 0),
            lit(Unit::Pixel, 0),
            Op::Above { a: 16, b: 17 },
            Op::And { a: 9, b: 12 },
            Op::And { a: 15, b: 18 },
            Op::And { a: 19, b: 20 },
        ]);
    }
    a1::Request {
        schema: "ami.a1.v1".into(),
        observation: "unbound".into(),
        domain: "integer.v1".into(),
        steps,
    }
}
pub struct Template {
    context: Context,
    task: Task,
    pattern: a1::Pattern,
}
pub struct Binding<'a> {
    template: &'a Template,
    input: &'a Input,
    facts: Facts,
    literals: [(usize, Value); 6],
    len: usize,
}
#[derive(Debug, Clone, Serialize, PartialEq, Eq)]
pub struct Decision {
    pub source: String,
    pub region: String,
    pub task: Task,
    pub facts: Facts,
    pub answer: Truth,
}
fn decision(r: &Input, task: Task, facts: Facts, answer: Truth) -> Decision {
    Decision {
        source: r.observation.id.clone(),
        region: r.region.id.clone(),
        task,
        facts,
        answer,
    }
}
impl Template {
    pub fn new(input: &Input, task: Task) -> Result<Self> {
        Self::registered(input, task, None)
    }
    pub fn registered(
        input: &Input,
        task: Task,
        registry: Option<&a1::math::Registry>,
    ) -> Result<Self> {
        descriptor(input)?;
        let request = program(task);
        if let Some(reg) = registry {
            reg.admit(&request).map_err(|_| bad("not_registered"))?;
        }
        Ok(Self {
            context: input.expected.context.clone(),
            task,
            pattern: a1::Pattern::compile(request).map_err(failed)?,
        })
    }
    pub fn inspect(&self) -> Json {
        json!({"schema":"ami.a2.template.v1","context":self.context,"task":self.task,
            "prototype":self.pattern.prototype(),"slots":match self.task{
                Task::Selected=>vec![1,2,6],Task::Warmer=>vec![0],Task::Joint=>vec![1,2,6,10,13,16]},
            "frame_0":self.context.frame,"temperature_difference":"integer milli-C delta, >9999 means >=10000"})
    }
    pub fn bind<'a>(&'a self, input: &'a Input) -> Result<Binding<'a>> {
        if input.expected.context != self.context {
            return Err(bad("template_context"));
        }
        let facts = adapt(input, self.task)?;
        let (literals, len) = slots(self.task, facts)?;
        Ok(Binding {
            template: self,
            input,
            facts,
            literals,
            len,
        })
    }
}
impl Binding<'_> {
    fn evaluate(&self) -> Result<([Value; a1::LIMIT], usize)> {
        self.template
            .pattern
            .apply(&self.literals[..self.len])
            .map_err(failed)
    }
    pub fn execute(&self) -> Result<Decision> {
        let (trace, n) = self.evaluate()?;
        let Value::Truth(t) = trace[n - 1] else {
            return Err(err("failed", "answer_type"));
        };
        Ok(decision(self.input, self.template.task, self.facts, t))
    }
    pub fn inspect(&self) -> Json {
        json!({"input":self.input,"facts":self.facts,"literals":self.literals[..self.len],"plan":self.template.inspect()})
    }
    pub fn trace(&self) -> Result<Json> {
        let (values, n) = self.evaluate()?;
        let mut result = self.inspect();
        result["trace"] = json!(values[..n]);
        result["decision"] = json!(self.execute()?);
        Ok(result)
    }
    pub fn verify_immutable(&self) -> Result<()> {
        let mut r = program(self.template.task);
        r.observation = self.input.observation.id.clone();
        for &(i, v) in &self.literals[..self.len] {
            match (&mut r.steps[i], v) {
                (Op::Interval { bounds, .. }, Value::Interval(b)) => *bounds = b,
                (Op::Point { xy, .. }, Value::Point(p)) => *xy = p,
                _ => return Err(invalid("slot")),
            }
        }
        let immutable = a1::plan(&r).map_err(failed)?.execute().map_err(failed)?;
        let (v, n) = self.evaluate()?;
        if immutable.values() != &v[..n] || immutable.observation != self.input.expected.id {
            return Err(err("failed", "immutable_mismatch"));
        }
        Ok(())
    }
}
fn fixed(input: &Input, task: Task) -> Result<Decision> {
    let f = adapt(input, task)?;
    let cmp = |b: Bounds, n: i64| {
        if b.lo > n {
            Truth::True
        } else if b.hi <= n {
            Truth::False
        } else {
            Truth::Unknown
        }
    };
    let b = f.b;
    let inside = b.lo[0] >= 0 && b.lo[1] >= 200 && b.hi[0] <= 815 && b.hi[1] <= 415;
    let selected = || Truth::from(inside).and(cmp(b.bounds, 25000));
    let t = match task {
        Task::Selected => selected(),
        Task::Warmer => cmp(f.delta.ok_or(invalid("delta"))?, 9999),
        Task::Joint => {
            let a = f.a.ok_or(invalid("a"))?;
            selected()
                .and(cmp(f.delta.ok_or(invalid("delta"))?, 9999))
                .and(cmp(a.bounds, 0))
                .and((a.hi[1] < b.lo[1]).into())
        }
    };
    Ok(decision(input, task, f, t))
}
pub fn run(r: &Input, task: Task, route: Route, cached: Option<&Template>) -> Result<Decision> {
    match route {
        Route::Fixed => fixed(r, task),
        Route::Fresh => Template::new(r, task)?.bind(r)?.execute(),
        Route::Reuse => {
            let t = cached.ok_or(bad("no_template"))?;
            if t.task != task {
                return Err(bad("template_task"));
            }
            t.bind(r)?.execute()
        }
        Route::Text => {
            let bytes = serde_json::to_vec(r).map_err(|_| invalid("encode"))?;
            let copy: Input = serde_json::from_slice(&bytes).map_err(|_| invalid("parse"))?;
            run(&copy, task, Route::Fresh, None)
        }
    }
}

/// A1.1 adapter. Bind the entire measured row to an exact closed rectangle
/// represented as a polygon. The A2 decoder owns the evidence checks.
pub fn extended_panel(input: &Input) -> Result<a1::Request> {
    use a1::math::{Data, Function};
    let facts = adapt(input, Task::Selected)?;
    let space = Space {
        frame: 0,
        unit: Unit::Pixel,
    };
    let math = |function, args| Op::Math { function, args };
    Ok(a1::Request {
        schema: "ami.a11.v1".into(),
        domain: "typed.v1".into(),
        observation: input.expected.id.clone(),
        steps: vec![
            Op::Input {
                data: Data::Polygon(
                    space,
                    vec![[0., 200.], [815., 200.], [815., 415.], [0., 415.]],
                ),
            },
            Op::Point {
                space,
                xy: facts.b.lo,
            },
            Op::Point {
                space,
                xy: facts.b.hi,
            },
            math(Function::Coordinates, vec![1]),
            math(Function::Coordinates, vec![2]),
            math(Function::InPolygon, vec![0, 3]),
            math(Function::InPolygon, vec![0, 4]),
            Op::And { a: 5, b: 6 },
            Op::Interval {
                unit: Unit::MilliC,
                bounds: Some(facts.b.bounds),
            },
            Op::Interval {
                unit: Unit::MilliC,
                bounds: Some(exact(25000)),
            },
            Op::Above { a: 8, b: 9 },
            Op::And { a: 7, b: 10 },
        ],
    })
}
