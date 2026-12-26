//! A1: exact, bounded, observation-local straight-line programs.
mod graph;
pub mod math;
pub use graph::{Edge, Graph, Node, Path};
use serde::{Deserialize, Serialize};
use serde_json::{Value as Json, json};
pub const LIMIT: usize = 32;
#[derive(Clone, Copy, Debug, Deserialize, Serialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum Unit {
    Count,
    Pixel,
    Mm,
    MilliC,
}
#[derive(Clone, Copy, Debug, Deserialize, Serialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Space {
    pub frame: u32,
    pub unit: Unit,
}
#[derive(Clone, Copy, Debug, Deserialize, Serialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum Truth {
    False,
    Unknown,
    True,
}
impl Truth {
    pub fn and(self, b: Self) -> Self {
        use Truth::*;
        match (self, b) {
            (False, _) | (_, False) => False,
            (True, True) => True,
            _ => Unknown,
        }
    }
    pub fn negate(self) -> Self {
        match self {
            Self::True => Self::False,
            Self::False => Self::True,
            Self::Unknown => Self::Unknown,
        }
    }
}
impl From<bool> for Truth {
    fn from(b: bool) -> Self {
        if b { Self::True } else { Self::False }
    }
}
pub type XY = [i64; 2];
#[derive(Clone, Copy, Debug, Deserialize, Serialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Bounds {
    pub lo: i64,
    pub hi: i64,
}
impl Bounds {
    pub fn above(self, b: Self) -> Truth {
        if self.lo > b.hi {
            Truth::True
        } else if self.hi <= b.lo {
            Truth::False
        } else {
            Truth::Unknown
        }
    }
}
#[derive(Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Request {
    pub schema: String,
    pub observation: String,
    pub domain: String,
    pub steps: Vec<Op>,
}
#[derive(Debug, Deserialize, Serialize)]
#[serde(tag = "op", rename_all = "snake_case", deny_unknown_fields)]
pub enum Op {
    Input {
        data: math::Data,
    },
    Math {
        function: math::Function,
        args: Vec<usize>,
    },
    Truth {
        value: Truth,
    },
    And {
        a: usize,
        b: usize,
    },
    Or {
        a: usize,
        b: usize,
    },
    Not {
        a: usize,
    },
    Require {
        a: usize,
    },
    Point {
        space: Space,
        xy: XY,
    },
    Vector {
        space: Space,
        xy: XY,
    },
    Region {
        space: Space,
        lo: XY,
        hi: XY,
    },
    Translate {
        point: usize,
        vector: usize,
        to_frame: u32,
    },
    Distance {
        a: usize,
        b: usize,
    },
    Contains {
        region: usize,
        point: usize,
    },
    Intersects {
        a: usize,
        b: usize,
    },
    Interval {
        unit: Unit,
        bounds: Option<Bounds>,
    },
    Add {
        a: usize,
        b: usize,
    },
    Above {
        a: usize,
        b: usize,
    },
    Simplify {
        terms: Vec<[i64; 2]>,
    },
    Evaluate {
        expr: usize,
        x: i64,
    },
    Equivalent {
        a: usize,
        b: usize,
    },
    Graph {
        graph: Graph,
    },
    Path {
        graph: usize,
        from: Node,
        to: Node,
    },
    Reachable {
        path: usize,
    },
    Cycle {
        graph: usize,
    },
}
#[derive(Clone, Copy, Debug, Serialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum Kind {
    Math(math::Type),
    Truth,
    Point(Space),
    Vector(Space),
    Region(Space),
    Interval(Unit),
    Affine,
    Graph(u8),
    Path,
}
#[derive(Clone, Copy, Debug, Serialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum Value {
    Input(usize),
    Object(usize),
    Truth(Truth),
    Point(XY),
    Vector(XY),
    Region(XY, XY),
    Interval(Option<Bounds>),
    Affine([i64; 2]),
    Graph(usize),
    Path(Path),
}
#[derive(Clone, Copy, Debug, Serialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum Status {
    Impossible,
    Insufficient,
    Unsupported,
    Unstable,
    Exhausted,
    Invalid,
    Incompatible,
    Refused,
    Failed,
}
#[derive(Clone, Copy, Debug, Serialize, PartialEq, Eq)]
pub struct Error {
    pub status: Status,
    pub step: Option<usize>,
    pub reason: &'static str,
}
#[derive(Debug)]
pub struct Plan<'a> {
    request: &'a Request,
    kinds: [Kind; LIMIT],
}
#[derive(Debug)]
pub struct Receipt<'a> {
    pub observation: &'a str,
    pub request: &'a Request,
    pub objects: Vec<math::Data>,
    values: [Value; LIMIT],
    len: usize,
}
impl Receipt<'_> {
    pub fn values(&self) -> &[Value] {
        &self.values[..self.len]
    }
    pub fn answer(&self) -> Value {
        self.values[self.len - 1]
    }
}
fn spatial(s: Space) -> bool {
    matches!(s.unit, Unit::Pixel | Unit::Mm)
}
pub fn plan(r: &Request) -> Result<Plan<'_>, Error> {
    use Status::*;
    let reject = |status, reason| Error {
        status,
        step: None,
        reason,
    };
    let extended = r.schema == "ami.a11.v1";
    if !extended && r.schema != "ami.a1.v1" {
        return Err(reject(Incompatible, "schema"));
    }
    if r.domain != if extended { "typed.v1" } else { "integer.v1" } {
        return Err(reject(Incompatible, "domain"));
    }
    if r.observation.trim().is_empty() || r.observation.len() > 128 {
        return Err(reject(Invalid, "observation"));
    }
    if r.steps.is_empty() {
        return Err(reject(Invalid, "empty"));
    }
    if r.steps.len() > LIMIT {
        return Err(reject(Refused, "step_limit"));
    }
    let mut kinds = [Kind::Truth; LIMIT];
    for (i, op) in r.steps.iter().enumerate() {
        use Op::*;
        let err = |status, reason| Error {
            status,
            reason,
            step: Some(i),
        };
        let get = |j: usize| kinds[..i].get(j).copied().ok_or(err(Invalid, "not_prior"));
        let mismatch = err(Incompatible, "port_type");
        let pair = |a, b| -> Result<Kind, Error> {
            let (x, y) = (get(a)?, get(b)?);
            if x == y {
                Ok(x)
            } else {
                Err(err(Incompatible, "type_unit_or_frame"))
            }
        };
        kinds[i] = match *op {
            Input { .. } | Math { .. } if !extended => return Err(err(Incompatible, "schema")),
            Input { ref data } => Kind::Math(data.port().map_err(|(s, r)| err(s, r))?),
            Math { function, ref args } => {
                if args.len() > 4 {
                    return Err(err(Exhausted, "operand_limit"));
                }
                let mut ports = [Kind::Truth; 4];
                for (p, &j) in ports.iter_mut().zip(args) {
                    *p = get(j)?
                }
                math::infer(function, &ports[..args.len()]).map_err(|(s, r)| err(s, r))?
            }
            Truth { .. } => Kind::Truth,
            And { a, b } | Or { a, b } if pair(a, b)? == Kind::Truth => Kind::Truth,
            Not { a } | Require { a } if get(a)? == Kind::Truth => Kind::Truth,
            Point { space, .. } if spatial(space) => Kind::Point(space),
            Vector { space, .. } if spatial(space) => Kind::Vector(space),
            Region { space, lo, hi } if spatial(space) => {
                if lo[0] > hi[0] || lo[1] > hi[1] {
                    return Err(err(Invalid, "inverted_region"));
                }
                Kind::Region(space)
            }
            Translate {
                point,
                vector,
                to_frame,
            } => match (get(point)?, get(vector)?) {
                (Kind::Point(s), Kind::Vector(v)) if s == v => Kind::Point(Space {
                    frame: to_frame,
                    ..s
                }),
                _ => return Err(err(Incompatible, "translation_space")),
            },
            Distance { a, b } => match pair(a, b)? {
                Kind::Point(s) => Kind::Interval(s.unit),
                _ => return Err(mismatch),
            },
            Contains { region, point } => match (get(region)?, get(point)?) {
                (Kind::Region(s), Kind::Point(t)) if s == t => Kind::Truth,
                _ => return Err(err(Incompatible, "containment_space")),
            },
            Intersects { a, b } if matches!(pair(a, b)?, Kind::Region(_)) => Kind::Truth,
            Interval { unit, bounds } => {
                if bounds.is_some_and(|v| v.lo > v.hi) {
                    return Err(err(Invalid, "contradictory_bounds"));
                }
                Kind::Interval(unit)
            }
            Add { a, b } | Above { a, b } => {
                let Kind::Interval(u) = pair(a, b)? else {
                    return Err(mismatch);
                };
                if matches!(op, Above { .. }) {
                    Kind::Truth
                } else {
                    if u == Unit::MilliC {
                        return Err(err(Incompatible, "absolute_temperature_sum"));
                    }
                    Kind::Interval(u)
                }
            }
            Simplify { ref terms } => {
                if terms.len() > 16 {
                    return Err(err(Refused, "term_limit"));
                }
                Kind::Affine
            }
            Evaluate { expr, .. } if get(expr)? == Kind::Affine => Kind::Interval(Unit::Count),
            Equivalent { a, b } if pair(a, b)? == Kind::Affine => Kind::Truth,
            Graph { ref graph } => {
                if !graph.valid() {
                    return Err(err(Invalid, "simple_graph"));
                }
                Kind::Graph(graph.nodes)
            }
            Path { graph, from, to } => {
                let Kind::Graph(n) = get(graph)? else {
                    return Err(mismatch);
                };
                if from.0 >= n || to.0 >= n {
                    return Err(err(Invalid, "node"));
                }
                Kind::Path
            }
            Reachable { path } if get(path)? == Kind::Path => Kind::Truth,
            Cycle { graph } if matches!(get(graph)?, Kind::Graph(_)) => Kind::Truth,
            _ => return Err(mismatch),
        };
    }
    Ok(Plan { request: r, kinds })
}
impl<'a> Plan<'a> {
    pub fn request(&self) -> &'a Request {
        self.request
    }
    pub fn kinds(&self) -> &[Kind] {
        &self.kinds[..self.request.steps.len()]
    }
    pub fn execute(&self) -> Result<Receipt<'a>, Error> {
        self.execute_reusing(Vec::new())
    }
    pub fn execute_reusing(&self, mut objects: Vec<math::Data>) -> Result<Receipt<'a>, Error> {
        objects.clear();
        self.execute_with(objects, |_| None)
    }
    fn execute_with(
        &self,
        mut objects: Vec<math::Data>,
        mut literal: impl FnMut(usize) -> Option<Value>,
    ) -> Result<Receipt<'a>, Error> {
        use Value::*;

        let mut values = [Truth(self::Truth::Unknown); LIMIT];
        for (i, op) in self.request.steps.iter().enumerate() {
            let fail = |status, reason| Error {
                status,
                step: Some(i),
                reason,
            };
            let narrow = |x: i128| i64::try_from(x).map_err(|_| fail(Status::Failed, "overflow"));
            let graph = |j: usize| match &self.request.steps[j] {
                Op::Graph { graph } => graph,
                _ => unreachable!(),
            };
            macro_rules! read {
                ($kind:ident,$j:expr) => {
                    match values[$j] {
                        $kind(x) => x,
                        _ => unreachable!(),
                    }
                };
            }
            if let Some(value) = literal(i) {
                values[i] = value;
                continue;
            }
            values[i] = match *op {
                Op::Input { .. } => Input(i),
                Op::Math { function, ref args } => {
                    match math::apply(
                        function,
                        &self.kinds,
                        self.request,
                        &values[..i],
                        &objects,
                        args,
                    )
                    .map_err(|(s, r)| fail(s, r))?
                    {
                        math::Out::Core(v) => v,
                        math::Out::New(o) => {
                            let j = objects.len();
                            objects.push(o);
                            Object(j)
                        }
                    }
                }
                Op::Truth { value } => Truth(value),
                Op::And { a, b } => Truth(read!(Truth, a).and(read!(Truth, b))),
                Op::Or { a, b } => Truth(
                    read!(Truth, a)
                        .negate()
                        .and(read!(Truth, b).negate())
                        .negate(),
                ),
                Op::Not { a } => Truth(read!(Truth, a).negate()),
                Op::Require { a } => match read!(Truth, a) {
                    self::Truth::Unknown => {
                        return Err(fail(Status::Refused, "insufficient_evidence"));
                    }
                    v => Truth(v),
                },
                Op::Point { xy, .. } => Point(xy),
                Op::Vector { xy, .. } => Vector(xy),
                Op::Region { lo, hi, .. } => Region(lo, hi),
                Op::Translate { point, vector, .. } => {
                    let (p, v) = (read!(Point, point), read!(Vector, vector));
                    Point([
                        narrow(p[0] as i128 + v[0] as i128)?,
                        narrow(p[1] as i128 + v[1] as i128)?,
                    ])
                }
                Op::Distance { a, b } => {
                    let (x, y) = (read!(Point, a), read!(Point, b));
                    let d = narrow(x[0].abs_diff(y[0]) as i128 + x[1].abs_diff(y[1]) as i128)?;
                    Interval(Some(Bounds { lo: d, hi: d }))
                }
                Op::Contains { region, point } => {
                    let Region(lo, hi) = values[region] else {
                        unreachable!()
                    };
                    let p = read!(Point, point);
                    Truth((0..2).all(|j| lo[j] <= p[j] && p[j] <= hi[j]).into())
                }
                Op::Intersects { a, b } => {
                    let (Region(l, h), Region(x, y)) = (values[a], values[b]) else {
                        unreachable!()
                    };
                    Truth((0..2).all(|j| l[j] <= y[j] && x[j] <= h[j]).into())
                }
                Op::Interval { bounds, .. } => Interval(bounds),
                Op::Add { a, b } => Interval(match (read!(Interval, a), read!(Interval, b)) {
                    (Some(x), Some(y)) => Some(Bounds {
                        lo: narrow(x.lo as i128 + y.lo as i128)?,
                        hi: narrow(x.hi as i128 + y.hi as i128)?,
                    }),
                    _ => None,
                }),
                Op::Above { a, b } => Truth(match (read!(Interval, a), read!(Interval, b)) {
                    (Some(x), Some(y)) => x.above(y),
                    _ => self::Truth::Unknown,
                }),
                Op::Simplify { ref terms } => {
                    let sum = |j: usize| narrow(terms.iter().map(|t| t[j] as i128).sum());
                    Affine([sum(0)?, sum(1)?])
                }
                Op::Evaluate { expr, x } => {
                    let [a, b] = read!(Affine, expr);
                    let y = narrow(a as i128 * x as i128 + b as i128)?;
                    Interval(Some(Bounds { lo: y, hi: y }))
                }
                Op::Equivalent { a, b } => Truth((read!(Affine, a) == read!(Affine, b)).into()),
                Op::Graph { .. } => Graph(i),
                Op::Path { graph: g, from, to } => Path(graph(g).path(from, to)),
                Op::Reachable { path } => Truth((read!(Path, path).len > 0).into()),
                Op::Cycle { graph: g } => Truth(graph(g).cycle().into()),
            };
        }
        Ok(Receipt {
            objects,
            observation: &self.request.observation,
            request: self.request,
            values,
            len: self.request.steps.len(),
        })
    }
}
pub const CONTRACTS: &[(&str, &str)] = &[
    ("truth", "value: true|false|unknown (strings) -> truth"),
    ("and", "a,b: truth -> truth"),
    ("or", "a,b: truth -> truth"),
    ("not", "a: truth -> truth"),
    ("require", "a: truth -> known truth or refusal"),
    ("point", "space,xy -> point"),
    ("vector", "space,xy -> vector"),
    ("region", "space,lo,hi -> closed rectangle"),
    ("translate", "point,vector,to_frame -> point (axes aligned)"),
    ("distance", "a,b: points -> exact L1 interval"),
    ("contains", "region,point -> truth"),
    ("intersects", "a,b: regions -> truth"),
    ("interval", "unit,bounds -> closed interval or missing"),
    ("above", "a,b: intervals -> strict greater truth"),
    ("add", "a,b: non-temperature intervals -> interval"),
    ("simplify", "terms: [[a,b],...] -> canonical sum of a*x+b"),
    ("evaluate", "expr,x -> count interval"),
    ("equivalent", "a,b: affine -> truth over integers"),
    (
        "graph",
        "graph: {nodes,directed,edges:[{from,to}]} -> graph",
    ),
    ("path", "graph,from,to -> shortest witness or empty"),
    ("reachable", "path -> truth"),
    ("cycle", "graph -> truth"),
];
pub fn inspect() -> Json {
    json!({"schema":"ami.a1.v1","domain":"integer.v1","observation":"1..128 UTF8 bytes, nonblank",
    "steps":"1..32, op and arguments, references are earlier zero-based indices",
    "space":"{frame:u32,unit:pixel|mm}","xy":"[i64,i64]","bounds":"{lo:i64,hi:i64} or null",
    "units":["pixel","mm","count","milli_c"],"limits":{"nodes":16,"terms":16,"steps":LIMIT},
    "contracts":CONTRACTS})
}

// Internal compiled A1 program. Only compatible point and interval literals
// can be replaced. Never expose the prototype as observation provenance.
pub(crate) struct Pattern {
    prototype: Request,
    kinds: [Kind; LIMIT],
}
impl Pattern {
    pub(crate) fn prototype(&self) -> &Request {
        &self.prototype
    }
    pub(crate) fn compile(prototype: Request) -> Result<Self, Error> {
        let kinds = plan(&prototype)?.kinds;
        Ok(Self { prototype, kinds })
    }
    pub(crate) fn apply(&self, slots: &[(usize, Value)]) -> Result<([Value; LIMIT], usize), Error> {
        let p = Plan {
            request: &self.prototype,
            kinds: self.kinds,
        };
        let mut prev = None;
        for &(i, v) in slots {
            let valid = match (p.request.steps.get(i), v) {
                (Some(Op::Point { .. }), Value::Point(_)) => true,
                (Some(Op::Interval { .. }), Value::Interval(Some(b))) => b.lo <= b.hi,
                _ => false,
            };
            if !valid || prev.is_some_and(|j| i <= j) {
                return Err(Error {
                    status: Status::Incompatible,
                    step: Some(i),
                    reason: "invalid_literal_slot",
                });
            }
            prev = Some(i);
        }
        let mut it = slots.iter().peekable();
        let r = p.execute_with(Vec::new(), move |i| it.next_if(|s| s.0 == i).map(|s| s.1))?;
        Ok((r.values, r.len))
    }
}
