//! Opt-in observation-local companion to A1.1. No automatic casts.
mod finite;
mod graded;
mod numeric;
use crate::a1::{Space, Truth};
pub use graded::{Curve, combine};
use serde::{Deserialize, Serialize};
pub type R<T> = Result<T, &'static str>;

macro_rules! values {
 ($($k:ident($t:ty)),*)=>{
 #[derive(Clone,Debug,Serialize,Deserialize,PartialEq)]
 #[serde(rename_all="snake_case")]
 pub enum Value { $($k($t)),* }
 #[derive(Clone,Copy,Debug,Serialize,PartialEq,Eq,Hash)]
 pub enum Kind { $($k),* }
 impl Value {pub fn kind(&self)->Kind{match self {$(Self::$k(_)=>Kind::$k),*}}}
 }
}
values! {
 Set((u16,u64)),Atom((u16,u8)),Relation((u16,u16,Vec<[u8;2]>)),
 Truth(Truth),Count(u16),Evidence(Vec<Truth>),
 Reading((Space,f64)),Curve((Space,Curve)),Grade(Option<f64>),Exponent(f64),
 Grades(Vec<Option<f64>>),Anchors((u16,Vec<f64>)),Similarity(f64),
 Distribution(Vec<f64>),Bits(f64),Costs((u16,Vec<u32>)),
 Polygon((Space,Vec<[f64;2]>)),Area((Space,f64)),Samples((Space,Vec<[f64;2]>)),
 Probability(f64),Confidence(f64),Preference(f64),Utility(f64)
}

#[derive(Debug, Serialize)]
pub struct Entry {
    pub id: &'static str,
    pub family: &'static str,
    pub inputs: &'static [Kind],
    pub output: Kind,
    pub property: &'static str,
}
macro_rules! ports {
 ($(($id:literal,$family:literal,[$($input:ident),*],$out:ident,$law:literal),)*)=>{
 pub static PORTS:&[Entry]=&[$(Entry{id:$id,family:$family,inputs:&[$(Kind::$input),*],output:Kind::$out,property:$law}),*];
 }
}
ports! {
("union", "sets", [Set,Set], Set, "commutative"),
("intersection", "sets", [Set,Set], Set, "commutative"),
("difference", "sets", [Set,Set], Set, ""),
("symmetric_difference", "sets", [Set,Set], Set, "commutative"),
("subset", "sets", [Set,Set], Truth, ""),
("member", "sets", [Atom,Set], Truth, ""),
("cardinality", "sets", [Set], Count, ""),
("cartesian", "sets", [Set,Set], Relation, ""),
("inverse_relation", "relations", [Relation], Relation, "involution"),
("compose_relation", "relations", [Relation,Relation], Relation, ""),
("closure", "relations", [Relation], Relation, "idempotent"),
("domain", "relations", [Relation], Set, ""),
("image", "relations", [Set,Relation], Set, ""),
("equivalence", "relations", [Relation], Truth, ""),
("partial_order", "relations", [Relation], Truth, ""),
("total_order", "relations", [Relation], Truth, ""),
("preserves", "relations", [Relation,Relation,Relation], Truth, ""),
("at_least", "logic", [Evidence,Count], Truth, ""),
("exactly", "logic", [Evidence,Count], Truth, ""),
("all", "logic", [Evidence], Truth, ""),
("any", "logic", [Evidence], Truth, ""),
("resolve", "logic", [Truth,Truth], Truth, "commutative"),
("xor", "logic", [Truth,Truth], Truth, "commutative"),
("both", "logic", [Truth,Truth], Truth, "commutative"),
("either", "logic", [Truth,Truth], Truth, "commutative"),
("negate", "logic", [Truth], Truth, "involution"),
("entails", "logic", [Truth,Truth], Truth, ""),
("membership", "fuzzy", [Reading,Curve], Grade, ""),
("minimum", "fuzzy", [Grade,Grade], Grade, "commutative"),
("maximum", "fuzzy", [Grade,Grade], Grade, "commutative"),
("product", "fuzzy", [Grade,Grade], Grade, "commutative"),
("sum_or", "fuzzy", [Grade,Grade], Grade, "commutative"),
("luk_and", "fuzzy", [Grade,Grade], Grade, "commutative"),
("luk_or", "fuzzy", [Grade,Grade], Grade, "commutative"),
("complement", "fuzzy", [Grade], Grade, ""),
("residuum", "fuzzy", [Grade,Grade], Grade, ""),
("hedge", "fuzzy", [Grade,Exponent], Grade, ""),
("cut", "fuzzy", [Grade,Grade], Truth, ""),
("eligible", "fuzzy", [Truth,Grade], Grade, ""),
("max_min", "fuzzy", [Grades,Grades], Grade, ""),
("cosine", "numeric", [Anchors,Anchors], Similarity, "commutative"),
("entropy", "numeric", [Distribution], Bits, ""),
("dominates", "numeric", [Costs,Costs], Truth, ""),
("within", "numeric", [Reading,Reading,Reading], Truth, ""),
("area", "numeric", [Polygon], Area, ""),
("perimeter", "numeric", [Polygon], Reading, ""),
("weighted", "numeric", [Samples], Reading, ""),
("fraction", "numeric", [Count,Count], Reading, ""),
("pair", "logic", [Truth,Truth], Evidence, ""),
("append", "logic", [Evidence,Truth], Evidence, ""),
("subrelation", "relations", [Relation,Relation], Truth, ""),
("grade_at", "fuzzy", [Grades,Count], Grade, ""),
}
pub fn find(id: &str) -> R<&'static Entry> {
    PORTS.iter().find(|e| e.id == id).ok_or("unsupported")
}
pub fn candidates<'a>(
    inputs: &'a [Kind],
    law: &'a str,
) -> impl Iterator<Item = &'static Entry> + 'a {
    PORTS
        .iter()
        .filter(move |e| e.inputs == inputs && (law.is_empty() || e.property == law))
}
#[derive(Deserialize, Serialize, Debug)]
#[serde(deny_unknown_fields)]
pub struct Program {
    pub schema: String,
    pub observation: String,
    pub inputs: Vec<Value>,
    pub steps: Vec<Step>,
}
#[derive(Deserialize, Serialize, Debug)]
#[serde(deny_unknown_fields)]
pub struct Step {
    pub op: String,
    pub args: Vec<usize>,
}
pub struct Plan<'a> {
    request: &'a Program,
    ops: Vec<&'static Entry>,
}
impl Program {
    pub fn plan(&self) -> R<Plan<'_>> {
        if self.schema != "ami.math.v1"
            || self.observation.is_empty()
            || self.observation.len() > 128
            || self.steps.is_empty()
        {
            return Err("invalid");
        }
        if self.inputs.len() > 64 || self.steps.len() > 32 {
            return Err("exhausted");
        }
        let mut kinds = Vec::new();
        for v in &self.inputs {
            validate(v)?;
            kinds.push(v.kind());
        }
        let mut ops = vec![];
        for s in &self.steps {
            let op = find(&s.op)?;
            if op.inputs.len() != s.args.len()
                || s.args
                    .iter()
                    .zip(op.inputs)
                    .any(|(&i, k)| kinds.get(i) != Some(k))
            {
                return Err("incompatible");
            }
            kinds.push(op.output);
            ops.push(op);
        }
        Ok(Plan { request: self, ops })
    }
}
impl Plan<'_> {
    pub fn execute(&self) -> R<Vec<Value>> {
        let mut values = Vec::with_capacity(self.ops.len());
        let n = self.request.inputs.len();
        for (s, e) in self.request.steps.iter().zip(&self.ops) {
            let mut args = [&Value::Count(0); 3];
            for (p, &i) in s.args.iter().enumerate() {
                args[p] = if i < n {
                    &self.request.inputs[i]
                } else {
                    &values[i - n]
                };
            }
            let args = &args[..s.args.len()];
            let result = match e.family {
                "sets" | "relations" => finite::apply(e.id, args),
                "numeric" => numeric::apply(e.id, args),
                _ => graded::apply(e.id, args),
            }?;
            validate(&result)?;
            if result.kind() != e.output {
                return Err("failed");
            }
            values.push(result);
        }
        Ok(values)
    }
}
fn validate(v: &Value) -> R<()> {
    use Value::*;
    let valid = match v {
        Grade(x) => x.is_none_or(graded::degree),
        Probability(x) | Confidence(x) | Preference(x) => graded::degree(*x),
        Grades(xs) => xs.len() <= 64 && xs.iter().flatten().copied().all(graded::degree),
        Evidence(xs) => xs.len() <= 64,
        Exponent(x) => x.is_finite() && *x > 0.,
        Atom((_, i)) => *i < 64,
        Relation((_, _, r)) => {
            r.len() <= 512
                && r.iter().flatten().all(|&i| i < 64)
                && r.windows(2).all(|p| p[0] < p[1])
        }
        Reading((_, x)) | Utility(x) => x.is_finite(),
        Area((_, x)) | Bits(x) => x.is_finite() && *x >= 0.,
        Similarity(x) => (-1.0..=1.).contains(x),
        Curve((_, c)) => c.valid(),
        Anchors((_, v)) => !v.is_empty() && v.len() <= 256 && v.iter().all(|x| x.is_finite()),
        Distribution(v) => {
            v.len() <= 256
                && v.iter().copied().all(graded::degree)
                && (v.iter().sum::<f64>() - 1.).abs() <= 1e-12
        }
        Costs((_, v)) => !v.is_empty() && v.len() <= 64,
        Polygon((_, v)) | Samples((_, v)) => {
            v.len() <= 64 && v.iter().flatten().all(|x| x.abs() <= 1e30)
        }
        Set(_) | Count(_) | Truth(_) => true,
    };
    if valid { Ok(()) } else { Err("invalid") }
}
