//! Bounded whole-degree capabilities. Registry entries retain their source graph.
use crate::{
    Representation,
    m32::{self, Branch, Capability, Evidence, Output},
    shortcut::{self, Op, Path},
};
use serde::Serialize;

#[derive(Debug, Copy, Clone, PartialEq, Eq, Serialize)]
pub struct Contract {
    pub ecliptic: bool,
    pub upper: u8,
    pub margin: u8,
    pub abstain_invalid: bool,
    pub tap: Option<usize>,
}
impl Default for Contract {
    fn default() -> Self {
        Self {
            ecliptic: true,
            upper: 180,
            margin: 2,
            abstain_invalid: false,
            tap: None,
        }
    }
}
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
pub struct Handle {
    pub index: usize,
    pub revision: u64,
}
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
pub enum Step {
    Primitive(Op),
    Call(Handle),
}
#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct Descriptor {
    pub contract: Contract,
    pub source: Vec<Step>,
    pub original: Path,
    pub implementation: Path,
    pub rules: Vec<&'static str>,
    /// Successful empirical observations are distinct from rewrite evidence.
    pub observations: usize,
    pub agreements: usize,
}
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
pub enum Failure {
    Invalid,
    Abstain,
    Stale,
    Capacity,
    Contract,
}
#[derive(Debug, PartialEq, Eq, Serialize)]
pub struct Answer {
    pub value: u8,
    pub margin: u8,
    pub intermediate: Option<u8>,
}
impl Descriptor {
    fn planner(&self, id: Handle) -> Capability {
        Capability {
            representation: Representation::AngularDistanceDegreesV1,
            degrees: true,
            ecliptic: self.contract.ecliptic,
            depth: 1,
            primary: Branch {
                domain: None,
                output: Output::Identity,
                floor: Evidence::Guaranteed(self.contract.margin),
                error: Some(0),
                ticks: Some(
                    (shortcut::ticks(&self.implementation)
                        + self
                            .contract
                            .tap
                            .map_or(0, |t| shortcut::ticks(&self.original[..t])))
                        as u16,
                ),
                revision: id.revision,
                source: id.index as u32,
            },
            fallback: None,
        }
    }
    pub fn evaluate(&self, x: u16) -> Result<Answer, Failure> {
        if x > self.contract.upper.into() {
            return Err(if self.contract.abstain_invalid {
                Failure::Abstain
            } else {
                Failure::Invalid
            });
        }
        let value = shortcut::execute(&self.implementation, x).ok_or(Failure::Invalid)?;
        let intermediate = if let Some(t) = self.contract.tap {
            Some(
                shortcut::execute(self.original.get(..t).ok_or(Failure::Contract)?, x)
                    .ok_or(Failure::Invalid)?,
            )
        } else {
            None
        };
        Ok(Answer {
            value,
            margin: self.contract.margin,
            intermediate,
        })
    }
    pub fn interchangeable(&self, other: &Self) -> bool {
        self.contract == other.contract
            && (0..=181)
                .chain([u16::MAX])
                .all(|x| self.evaluate(x) == other.evaluate(x))
    }
}
#[derive(Default, Debug, Serialize)]
pub struct Registry {
    entries: Vec<(Handle, Descriptor)>,
}
impl Registry {
    pub fn inspect(&self, id: Handle) -> Result<&Descriptor, Failure> {
        let (bound, d) = self.entries.get(id.index).ok_or(Failure::Stale)?;
        if *bound != id {
            return Err(Failure::Stale);
        }
        for step in &d.source {
            if let Step::Call(h) = step {
                self.inspect(*h)?;
            }
        }
        Ok(d)
    }
    pub fn call(&self, id: Handle, x: u16) -> Result<Answer, Failure> {
        self.inspect(id)?.evaluate(x)
    }
    /// Only credited after a caller supplies an independently checked result.
    pub fn observe(&mut self, id: Handle, agreed: bool) -> Result<(), Failure> {
        self.inspect(id)?;
        let d = &mut self.entries[id.index].1;
        d.observations = d.observations.saturating_add(1);
        d.agreements = d.agreements.saturating_add(usize::from(agreed));
        Ok(())
    }
    /// Reconstruct the original path under the current dependencies.
    pub fn decompose(&self, id: Handle) -> Result<&[Op], Failure> {
        Ok(&self.inspect(id)?.original)
    }
    pub fn register(
        &mut self,
        contract: Contract,
        source: Vec<Step>,
        simplify: bool,
    ) -> Result<Handle, Failure> {
        if source.is_empty() || source.len() > 16 || contract.upper > 180 || contract.margin > 180 {
            return Err(Failure::Contract);
        }
        let mut original = vec![];
        for op in &source {
            match op {
                Step::Primitive(o) => original.push(*o),
                Step::Call(h) => {
                    let c = self.inspect(*h)?;
                    if c.contract != contract || contract.tap.is_some() || contract.upper != 180 {
                        return Err(Failure::Contract);
                    }
                    original.extend_from_slice(&c.original)
                }
            }
        }
        if !shortcut::valid(&original)
            || contract
                .tap
                .is_some_and(|t| original.get(..t).is_none_or(|s| !shortcut::valid(s)))
        {
            return Err(Failure::Contract);
        }
        let mut d = Descriptor {
            contract,
            source,
            implementation: original.clone(),
            original,
            rules: vec![],
            observations: 0,
            agreements: 0,
        };
        if simplify && contract.tap.is_none() {
            let search = shortcut::propose(&d.original, true);
            let w = search.best();
            if !shortcut::proof(&d.original, w) || !shortcut::verify(&d.original, &w.path) {
                return Err(Failure::Contract);
            }
            d.implementation = w.path.clone();
            d.rules = w.rules.clone();
        }
        for (h, old) in &self.entries {
            if old.contract == d.contract
                && old.source == d.source
                && old.implementation == d.implementation
            {
                return Ok(*h);
            }
        }
        if self.entries.len() >= 64 {
            return Err(Failure::Capacity);
        }
        let id = Handle {
            index: self.entries.len(),
            revision: 1,
        };
        self.entries.push((id, d));
        Ok(id)
    }
    // Only primitive slots can be rebound. Composite definitions are immutable,
    // so no replacement can introduce a back edge.
    pub fn replace(&mut self, id: Handle, op: Op) -> Result<Handle, Failure> {
        let d = self.inspect(id)?;
        if !matches!(d.source.as_slice(), [Step::Primitive(_)]) || !shortcut::valid(&[op]) {
            return Err(Failure::Contract);
        }
        let (h, slot) = &mut self.entries[id.index];
        h.revision += 1;
        slot.source = vec![Step::Primitive(op)];
        slot.original = vec![op];
        slot.implementation = vec![op];
        slot.rules.clear();
        slot.observations = 0;
        slot.agreements = 0;
        Ok(*h)
    }
    pub fn plan(&self, task: m32::Task, ids: &[Handle]) -> Result<m32::Plan, Failure> {
        // A common angular type does not imply the same transformation.
        // The first requested handle fixes the semantics of alternatives.
        if let Some((first, rest)) = ids.split_first() {
            let reference = self.inspect(*first)?;
            for id in rest {
                if !reference.interchangeable(self.inspect(*id)?) {
                    return Err(Failure::Contract);
                }
            }
        }
        let caps: Result<Vec<_>, _> = ids
            .iter()
            .map(|&id| {
                let d = self.inspect(id)?;
                if d.contract.upper != 180 {
                    return Err(Failure::Contract);
                }
                Ok(d.planner(id))
            })
            .collect();
        Ok(m32::plan(task, &caps?, m32::Policy::Aware))
    }
}
