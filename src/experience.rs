//! Bounded empirical evidence, distinct from certified admission.
use crate::m32::*;
use serde::Serialize;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
pub struct Utility {
    pub reward: u16,
    pub error: u16,
    pub abstain: u16,
    pub tenths: u16,
    pub latency: u16,
    pub workspace: u16,
    pub coverage: u8,
}
impl Utility {
    pub fn value(self, p: [f64; 3], cost: f64) -> f64 {
        p[0] * self.reward as f64
            - p[1] * self.error as f64
            - p[2] * self.abstain as f64
            - cost * self.tenths as f64 / 10.
    }
}
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
pub struct Route {
    pub cap: Capability,
    pub workspace: u16,
    /// Certified percentage with and without the active fallback, respectively.
    pub coverage: [u8; 2],
}
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
pub enum Block {
    Contract(Reason),
    Workspace,
    Latency,
    Coverage,
}
impl Route {
    pub fn guard(self, t: Task, u: Utility) -> Result<(), Block> {
        self.cap.eligible(t).map_err(Block::Contract)?;
        if self.workspace > u.workspace {
            return Err(Block::Workspace);
        }
        let (cost, fb) = self.cap.chain(t);
        if cost.is_none_or(|c| c > u.latency.into()) {
            return Err(Block::Latency);
        }
        let cert = self.coverage[usize::from(!fb)];
        if cert > 100 || cert < u.coverage {
            return Err(Block::Coverage);
        }
        Ok(())
    }
    pub fn admit(self, t: Task, u: Utility) -> Result<(), Block> {
        self.guard(t, u)?;
        self.cap.feasible(t).map_err(Block::Contract)
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
pub enum Method {
    Raw,
    Smoothed,
    Bayes,
    Conservative,
    Pooled,
    Shared,
    Accuracy,
    Shadow,
    Static,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
pub struct Key {
    route: Route,
    active: bool,
    domain: Option<Domain>,
    task: Option<(Task, Utility)>,
}
impl Key {
    pub fn new(route: Route, t: Task, u: Utility, m: Method) -> Self {
        Self {
            route,
            active: route.cap.chain(t).1,
            domain: (m != Method::Pooled).then_some(t.domain),
            task: (!matches!(m, Method::Pooled | Method::Shared)).then_some((t, u)),
        }
    }
}
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize)]
pub struct Counts {
    pub attempts: u64,
    pub correct: u64,
    pub wrong: u64,
    pub abstain: u64,
    pub fallback: u64,
    pub fallback_correct: u64,
    pub fallback_wrong: u64,
    pub fallback_abstain: u64,
    pub ticks: u64,
    pub pending: u64,
}
#[derive(Clone, Copy, Debug, Serialize)]
pub struct Estimate {
    pub p: [f64; 3],
    pub cost: f64,
    pub fallback: f64,
    pub mean: f64,
    pub score: f64,
    pub evidence: Counts,
}
impl Counts {
    pub fn predict(self, k: Key, u: Utility, m: Method) -> Estimate {
        let (a, b, c) = match m {
            Method::Raw => (0., 0., 0.),
            Method::Smoothed => (1., 1., 1.),
            _ => (2., 1., 1.),
        };
        let ratio = |x: f64, y: f64, prior| if y == 0. { prior } else { x / y };
        let coverage = ratio(
            (self.attempts - self.abstain) as f64 + a + b,
            self.attempts as f64 + a + b + c,
            2. / 3.,
        );
        let acc = ratio(
            self.correct as f64 + a,
            (self.correct + self.wrong) as f64 + a + b,
            0.5,
        );
        let p = [coverage * acc, coverage * (1. - acc), 1. - coverage];
        let fallback = ratio(self.fallback as f64, self.attempts as f64, 0.);
        let cap = k.route.cap;
        let cost = ratio(
            self.ticks as f64,
            self.attempts as f64,
            cap.depth as f64 + cap.primary.ticks.unwrap_or(u16::MAX) as f64,
        );
        let mean = u.value(p, cost);
        let score = match m {
            Method::Accuracy => acc,
            Method::Conservative => {
                mean - (u.reward as f64 + u.error as f64 + u.abstain as f64)
                    / ((1 + self.correct + self.wrong + self.abstain) as f64).sqrt()
            }
            _ => mean,
        };
        Estimate {
            p,
            cost,
            fallback,
            mean,
            score,
            evidence: self,
        }
    }
}
#[derive(Debug, Serialize)]
pub struct Ticket {
    key: Key,
    generation: u64,
    fallback: bool,
}
#[derive(Debug, Serialize, PartialEq)]
pub enum Update {
    Credited,
    Unavailable,
    Expired,
}
#[derive(Clone, Debug)]
pub struct History {
    entries: Vec<(Key, u64, Counts)>,
    limit: usize,
    generation: u64,
}
impl History {
    pub fn new(limit: usize) -> Self {
        assert!(limit > 0);
        Self {
            entries: vec![],
            limit,
            generation: 0,
        }
    }
    pub fn bytes(&self) -> usize {
        size_of::<Self>() + self.entries.capacity() * size_of::<(Key, u64, Counts)>()
    }
    pub fn get(&self, k: Key) -> Counts {
        self.entries
            .iter()
            .find(|e| e.0 == k)
            .map(|e| e.2)
            .unwrap_or_default()
    }
    /// Record observable events immediately. Only a decision creates a label ticket.
    pub fn observe(
        &mut self,
        key: Key,
        decision: bool,
        fallback: bool,
        ticks: u32,
    ) -> Option<Ticket> {
        let i = self
            .entries
            .iter()
            .position(|e| e.0 == key)
            .unwrap_or_else(|| {
                if self.entries.len() == self.limit {
                    self.entries.remove(0);
                }
                self.generation += 1;
                self.entries.push((key, self.generation, Counts::default()));
                self.entries.len() - 1
            });
        let (_, generation, c) = &mut self.entries[i];
        c.attempts += 1;
        c.ticks += ticks as u64;
        c.fallback += fallback as u64;
        if !decision {
            c.abstain += 1;
            c.fallback_abstain += fallback as u64;
            return None;
        }
        c.pending += 1;
        Some(Ticket {
            key,
            generation: *generation,
            fallback,
        })
    }
    /// Consuming a ticket prevents double credit. Never recreate evicted evidence.
    pub fn resolve(&mut self, t: Ticket, label: Option<bool>) -> Update {
        let Some((_, _, c)) = self
            .entries
            .iter_mut()
            .find(|e| e.0 == t.key && e.1 == t.generation)
        else {
            return Update::Expired;
        };
        c.pending -= 1;
        match label {
            Some(true) => {
                c.correct += 1;
                c.fallback_correct += t.fallback as u64
            }
            Some(false) => {
                c.wrong += 1;
                c.fallback_wrong += t.fallback as u64
            }
            None => return Update::Unavailable,
        }
        Update::Credited
    }
}
#[derive(Debug, Serialize)]
pub struct Ranking {
    pub candidates: Vec<Result<Estimate, Block>>,
    pub selected: Option<usize>,
}
pub fn best(values: impl Iterator<Item = (usize, f64)>) -> Option<usize> {
    values
        .reduce(|a, b| if b.1 > a.1 { b } else { a })
        .map(|e| e.0)
}
pub fn rank(routes: &[Route], t: Task, u: Utility, h: &History, m: Method) -> Ranking {
    let candidates: Vec<_> = routes
        .iter()
        .map(|&r| {
            if m != Method::Shadow {
                r.admit(t, u)?;
            }
            let key = Key::new(r, t, u, m);
            Ok(h.get(key).predict(key, u, m))
        })
        .collect();
    let selected = best(
        candidates
            .iter()
            .enumerate()
            .filter_map(|(i, e)| e.as_ref().ok().map(|v| (i, v.score))),
    );
    Ranking {
        candidates,
        selected,
    }
}
