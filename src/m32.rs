//! Finite angular decision contracts. All numeric bounds use whole degrees.
use serde::{Deserialize, Serialize};

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Domain {
    A,
    B,
    C,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Request {
    Below = 1,
    AtOrAbove = 2,
    Both = 3,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct Task {
    pub domain: Domain,
    pub threshold: u8,
    pub request: Request,
    pub mandatory: bool,
    pub fallback: bool,
    pub budget: Option<u16>,
    pub max_error: Option<u8>,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Evidence {
    Guaranteed(u8),
    Conditional(Domain, u8),
    Empirical(u8),
    Unknown,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Output {
    Identity,
    RoundFive,
    Constant(u8),
}
impl Output {
    fn range(self) -> (u8, u8) {
        match self {
            Self::Constant(x) => (x, x),
            _ => (0, 180),
        }
    }
}
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct Branch {
    pub domain: Option<Domain>,
    pub output: Output,
    pub floor: Evidence,
    pub error: Option<u8>,
    pub ticks: Option<u16>,
    pub revision: u64,
    pub source: u32,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct Capability {
    pub representation: crate::Representation,
    pub degrees: bool,
    pub ecliptic: bool,
    pub depth: u8,
    pub primary: Branch,
    pub fallback: Option<Branch>,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Policy {
    First,
    Cheapest,
    Fixed,
    Aware,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Reason {
    Type,
    Domain,
    Certificate,
    Budget,
    UnknownCost,
    MissingClass,
    Mandatory,
    Invalid,
}
#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
pub struct Candidate {
    pub contract: Capability,
    pub chain: Option<u32>,
    pub use_fallback: bool,
    pub rejected: Option<Reason>,
}
#[derive(Debug, Serialize)]
pub struct Plan {
    pub task: Task,
    pub policy: Policy,
    pub candidates: Vec<Candidate>,
    pub selected: Option<usize>,
}
impl Plan {
    pub fn current(&self, task: Task, catalog: &[Capability]) -> bool {
        self.task == task && self.candidates.iter().map(|c| &c.contract).eq(catalog)
    }
    pub fn bytes(&self) -> usize {
        size_of::<Self>() + self.candidates.capacity() * size_of::<Candidate>()
    }
}

fn floor(b: Branch, d: Domain) -> Option<u8> {
    match b.floor {
        Evidence::Guaranteed(u) => Some(u),
        Evidence::Conditional(x, u) if x == d => Some(u),
        _ => None,
    }
}
fn possible(b: Branch, t: Task) -> u8 {
    let (lo, hi) = b.output.range();
    let u = u16::from(floor(b, t.domain).unwrap_or(0));
    let h = u16::from(t.threshold);
    u8::from(u16::from(lo) + u < h) | (u8::from(u16::from(hi) >= h + u) << 1)
}
fn check(b: Branch, t: Task) -> Result<(), Reason> {
    if b.domain.is_some_and(|x| x != t.domain) {
        return Err(Reason::Domain);
    }
    if t.max_error.is_some_and(|m| b.error.is_none_or(|x| x > m)) {
        return Err(Reason::Certificate);
    }
    if b.output.range().1 > 180 || floor(b, t.domain).is_some_and(|u| u > 180) {
        return Err(Reason::Invalid);
    }
    Ok(())
}

impl Capability {
    pub fn typed(self) -> bool {
        self.representation == crate::Representation::AngularDistanceDegreesV1
            && self.degrees
            && self.ecliptic
    }
    pub fn chain(self, t: Task) -> (Option<u32>, bool) {
        let base = self
            .primary
            .ticks
            .map(|x| u32::from(x) + u32::from(self.depth));
        if t.fallback
            && let Some(f) = self.fallback
        {
            let total = base.zip(f.ticks).map(|(x, y)| x + u32::from(y));
            if t.budget
                .is_none_or(|m| total.is_some_and(|x| x <= m.into()))
            {
                return (total, true);
            }
        }
        (base, false)
    }
    pub fn eligible(self, t: Task) -> Result<(), Reason> {
        if !self.typed() {
            return Err(Reason::Type);
        }
        if t.threshold > 180 || self.depth == 0 {
            return Err(Reason::Invalid);
        }
        let (cost, fb) = self.chain(t);
        if let Some(m) = t.budget
            && cost.ok_or(Reason::UnknownCost)? > m.into()
        {
            return Err(Reason::Budget);
        }
        check(self.primary, t)?;
        if fb {
            check(self.fallback.unwrap(), t)?
        }
        Ok(())
    }
    pub fn feasible(self, t: Task) -> Result<(), Reason> {
        self.eligible(t)?;
        let mut mask = possible(self.primary, t);
        if self.chain(t).1 {
            mask |= possible(self.fallback.unwrap(), t)
        }
        if mask == 0 && t.mandatory {
            return Err(Reason::Mandatory);
        }
        if mask & t.request as u8 != t.request as u8 {
            return Err(Reason::MissingClass);
        }
        Ok(())
    }
}

// Unknown ranks after every valid finite value.
pub fn plan(task: Task, catalog: &[Capability], policy: Policy) -> Plan {
    let candidates: Vec<_> = catalog
        .iter()
        .map(|&contract| {
            let (chain, use_fallback) = contract.chain(task);
            let rejected = if policy == Policy::Aware {
                contract.feasible(task).err()
            } else {
                (!contract.typed()).then_some(Reason::Type)
            };
            Candidate {
                contract,
                chain,
                use_fallback,
                rejected,
            }
        })
        .collect();
    let selected = candidates
        .iter()
        .enumerate()
        .filter(|(_, c)| c.rejected.is_none())
        .min_by_key(|(i, c)| {
            let cost = c.chain.unwrap_or(u32::MAX);
            let b = c.contract.primary;
            let estimate = match b.floor {
                Evidence::Empirical(x) => x,
                _ => floor(b, task.domain).unwrap_or(u8::MAX),
            };
            match policy {
                Policy::First => (0, 0),
                Policy::Fixed => (u32::from(*i != 2), 0),
                Policy::Cheapest => (cost, 0),
                Policy::Aware => (cost, estimate),
            }
        })
        .map(|(i, _)| i);
    Plan {
        task,
        policy,
        candidates,
        selected,
    }
}
