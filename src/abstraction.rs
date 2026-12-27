//! A4 bounded discovery on three registered ordinal channels. Experimental only.
use crate::a1::{
    self, Op, Request, Truth, Value,
    math::{Data, Function},
};
use serde::{Deserialize, Serialize};
use std::collections::BTreeSet;
type Result<T> = std::result::Result<T, &'static str>;

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum Origin {
    Observed,
    Replay,
    Derived,
    Prediction,
    Selected,
    Shared,
}
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Input {
    pub id: String,
    pub values: [i64; 3],
    pub slots: [usize; 3],
    pub units: [String; 3],
    pub frames: [u32; 3],
    pub revision: u16,
    pub scope: String,
}
impl Input {
    pub fn normalize(&self) -> Result<[i64; 3]> {
        if self.id.is_empty()
            || self.id.len() > 48
            || self.scope != "ordinal"
            || self.revision != 1
            || self.frames != [self.frames[0]; 3]
        {
            return Err("scope");
        }
        let mut slots = self.slots;
        slots.sort();
        if slots != [0, 1, 2] {
            return Err("channels");
        }
        let mut out = [0; 3];
        let mut dimension = None;
        for i in 0..3 {
            let (dim, scale) = match self.units[i].as_str() {
                "mm" => ("length", 1),
                "cm" => ("length", 10),
                "ms" => ("time", 1),
                "s" => ("time", 1000),
                "px" => ("pixel", 1),
                "count" => ("count", 1),
                "rank" => ("rank", 1),
                "byte" => ("storage", 1),
                _ => return Err("unit"),
            };
            if dimension.is_some_and(|x| x != dim) {
                return Err("dimension");
            }
            dimension = Some(dim);
            let value = self.values[i].checked_mul(scale).ok_or("overflow")?;
            if value.unsigned_abs() > 1_000_000 {
                return Err("extent");
            }
            out[self.slots[i]] = value;
        }
        Ok(out)
    }
}
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Episode {
    pub input: Input,
    pub root: String,
    pub origin: Origin,
    pub check: bool,
    pub outcome: bool,
}
#[derive(Serialize, Deserialize, Clone, Copy, Debug, PartialEq, Eq)]
pub struct Atom {
    pub left: usize,
    pub right: usize,
    pub strict: bool,
}
#[derive(Serialize, Deserialize, Clone, Copy, Debug, PartialEq, Eq)]
pub struct Rule {
    pub first: Atom,
    pub second: Option<Atom>,
    pub either: bool,
}
impl Atom {
    fn test(self, x: [i64; 3]) -> bool {
        if self.strict {
            x[self.left] < x[self.right]
        } else {
            x[self.left] <= x[self.right]
        }
    }
    fn emit(self, ops: &mut Vec<Op>) -> Result<usize> {
        if self.left >= 3 || self.right >= 3 || self.left == self.right {
            return Err("atom");
        }
        let mut args = vec![self.left, self.right];
        if !self.strict {
            args.reverse()
        }
        ops.push(Op::Math {
            function: Function::RatLess,
            args,
        });
        if !self.strict {
            ops.push(Op::Not { a: ops.len() - 1 })
        }
        Ok(ops.len() - 1)
    }
}
impl Rule {
    fn test(self, x: [i64; 3]) -> bool {
        let a = self.first.test(x);
        match self.second {
            None => a,
            Some(b) if self.either => a || b.test(x),
            Some(b) => a && b.test(x),
        }
    }
    pub fn execute(self, input: &Input) -> Result<bool> {
        let x = input.normalize()?;
        let mut steps = x
            .into_iter()
            .map(|v| Op::Input {
                data: Data::Rational([v, 1]),
            })
            .collect();
        let a = self.first.emit(&mut steps)?;
        if let Some(second) = self.second {
            let b = second.emit(&mut steps)?;
            steps.push(if self.either {
                Op::Or { a, b }
            } else {
                Op::And { a, b }
            });
        }
        let req = Request {
            schema: "ami.a11.v1".into(),
            domain: "typed.v1".into(),
            observation: input.id.clone(),
            steps,
        };
        let receipt = a1::plan(&req)
            .map_err(|_| "plan")?
            .execute()
            .map_err(|_| "execute")?;
        if receipt.observation != input.id {
            return Err("receipt");
        }
        match receipt.answer() {
            Value::Truth(Truth::True) => Ok(true),
            Value::Truth(Truth::False) => Ok(false),
            _ => Err("unknown"),
        }
    }
}
fn probes() -> impl Iterator<Item = [i64; 3]> {
    (0..27).map(|i| [i / 9, i / 3 % 3, i % 3])
}
pub fn catalogue() -> Vec<Rule> {
    let mut raw = vec![];
    let mut atoms = vec![];
    for left in 0..3 {
        for right in 0..3 {
            if left != right {
                for strict in [true, false] {
                    let first = Atom {
                        left,
                        right,
                        strict,
                    };
                    atoms.push(first);
                    raw.push(Rule {
                        first,
                        second: None,
                        either: false,
                    });
                }
            }
        }
    }
    for (i, &first) in atoms.iter().enumerate() {
        for &second in &atoms[i + 1..] {
            for either in [false, true] {
                raw.push(Rule {
                    first,
                    second: Some(second),
                    either,
                })
            }
        }
    }
    let mut seen = BTreeSet::new();
    raw.retain(|r| seen.insert(probes().fold(0u32, |a, x| a * 2 + u32::from(r.test(x)))));
    raw
}
#[derive(Serialize, Debug)]
pub struct Record {
    pub candidate: Option<Rule>,
    pub status: &'static str,
    pub train: Vec<String>,
    pub validation: Vec<String>,
    pub excluded: Vec<String>,
    pub contradictions: Vec<String>,
    pub remaining: usize,
    pub surviving: Vec<usize>,
    pub investigate: Option<[i64; 3]>,
    pub roots: Vec<String>,
}
impl Record {
    pub fn accepted(&self) -> Option<Rule> {
        self.candidate.filter(|_| self.status == "validated")
    }
}
pub fn discover(space: &[Rule], rows: &[Episode], naive: bool) -> Result<Record> {
    if rows.len() > 512 {
        return Err("budget");
    }
    let mut ids = BTreeSet::new();
    let mut roots = BTreeSet::new();
    let mut train = vec![];
    let mut validation = vec![];
    let mut excluded = vec![];
    let mut contradictions = vec![];
    let mut tests = vec![];
    let mut surviving: Vec<_> = (0..space.len()).collect();
    let mut classes = [false; 2];
    for e in rows {
        if !ids.insert(&e.input.id) || e.root.is_empty() {
            return Err("identity");
        }
        let x = e.input.normalize()?;
        if !naive && (e.origin != Origin::Observed || !roots.insert(e.root.clone())) {
            excluded.push(e.input.id.clone());
            continue;
        }
        if e.check {
            tests.push(e);
            validation.push(e.input.id.clone())
        } else {
            train.push(e.input.id.clone());
            classes[e.outcome as usize] = true;
            surviving.retain(|&i| space[i].test(x) == e.outcome);
        }
    }
    let remaining = surviving.len();
    let candidate = surviving.first().map(|&i| space[i]);
    if let Some(rule) = candidate {
        for e in tests {
            if rule.execute(&e.input)? != e.outcome {
                contradictions.push(e.input.id.clone())
            }
            let x = e.input.normalize()?;
            surviving.retain(|&i| space[i].test(x) == e.outcome);
        }
    }
    let status = if candidate.is_none() {
        "inconsistent"
    } else if !contradictions.is_empty() {
        "refuted"
    } else if train.len() < 6 || validation.len() < 4 || !classes.iter().all(|b| *b) {
        "provisional"
    } else {
        "validated"
    };
    let investigate = if surviving.len() > 1 {
        probes().max_by_key(|&x| {
            let n = surviving.iter().filter(|&&i| space[i].test(x)).count();
            n.min(surviving.len() - n)
        })
    } else {
        None
    };
    Ok(Record {
        candidate,
        status,
        train,
        validation,
        excluded,
        contradictions,
        remaining,
        surviving,
        investigate,
        roots: roots.into_iter().collect(),
    })
}
#[cfg(test)]
mod tests {
    use super::*;
    fn input(v: [i64; 3]) -> Input {
        Input {
            id: "probe".into(),
            values: v,
            slots: [0, 1, 2],
            units: std::array::from_fn(|_| "count".into()),
            frames: [1; 3],
            revision: 1,
            scope: "ordinal".into(),
        }
    }
    #[test]
    fn every_order() {
        for r in catalogue() {
            for x in probes() {
                assert_eq!(r.execute(&input(x)), Ok(r.test(x)))
            }
        }
    }
    #[test]
    fn guarded() {
        let mut x = input([1, 2, 3]);
        x.frames[2] = 2;
        assert!(x.normalize().is_err());
        x.frames[2] = 1;
        x.units[0] = "cm".into();
        assert!(x.normalize().is_err());
        x.units[0] = "count".into();
        x.slots = [1, 1, 2];
        assert!(x.normalize().is_err());
    }
}
