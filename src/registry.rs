//! One-level, proof-carrying synthetic registry. No operator can invoke a slot.
use crate::shortcut::*;
use serde::Serialize;
use std::collections::VecDeque;
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
pub enum State {
    Proposed,
    Evaluating,
    Rejected,
    Validated,
    Shadow,
    Active,
    Suspended,
    Retired,
}
use State::*;
#[derive(Debug, Serialize)]
pub struct Change {
    pub request: usize,
    pub id: usize,
    pub revision: u64,
    pub state: State,
    pub reason: &'static str,
    pub path: Path,
    pub rules: Vec<&'static str>,
    pub estimate: i64,
}
struct Slot {
    id: usize,
    revision: u64,
    path: Path,
    winner: Proposal,
    state: State,
    successes: u8,
    gain: i64,
}
#[derive(Default, Debug, Serialize)]
pub struct Ledger {
    pub discovery: u64,
    pub build: u64,
    pub validation: u64,
    pub monitoring: u64,
    pub shadow: u64,
    pub serving: u64,
    pub transitions: u64,
    pub proposals: u64,
    pub rejected: u64,
    pub activated: u64,
    pub retired: u64,
    pub fallbacks: u64,
    pub peak: usize,
    pub moved: u64,
    pub bytes: usize,
    pub stale: u64,
}
impl Ledger {
    pub fn total(&self) -> u64 {
        self.discovery
            + self.build
            + self.validation
            + self.monitoring
            + self.shadow
            + self.serving
            + self.transitions
    }
}
#[derive(Default)]
pub struct Registry {
    slots: VecDeque<Slot>,
    pub log: VecDeque<Change>,
    pub ledger: Ledger,
}
#[derive(Clone, Copy)]
pub struct Request<'a> {
    pub i: usize,
    pub id: usize,
    pub path: &'a [Op],
    pub revision: u64,
    pub workspace: bool,
    pub shift: bool,
    pub conditional: bool,
    pub monitor: bool,
    pub toll: u32,
    pub fault: bool,
}
impl Registry {
    fn index(&self, id: usize) -> Option<usize> {
        self.slots.iter().position(|s| s.id == id)
    }
    pub fn contains(&self, id: usize) -> bool {
        self.index(id).is_some()
    }
    pub fn active(&self, id: usize) -> bool {
        self.index(id)
            .is_some_and(|i| self.slots[i].state == Active)
    }
    fn change(&mut self, i: usize, k: usize, state: State, reason: &'static str) {
        let s = &mut self.slots[k];
        s.state = state;
        if state == Shadow {
            s.successes = 0
        }
        if self.log.len() == 128 {
            self.log.pop_front();
        }
        self.log.push_back(Change {
            request: i,
            id: s.id,
            revision: s.revision,
            state,
            reason,
            path: s.path.clone(),
            rules: s.winner.rules.clone(),
            estimate: s.gain,
        });
        self.ledger.transitions += 1;
        self.ledger.activated += u64::from(state == Active);
        self.ledger.retired += u64::from(state == Retired);
        self.ledger.rejected += u64::from(state == Rejected);
    }
    fn retire(&mut self, i: usize, k: usize, reason: &'static str) {
        self.change(i, k, Suspended, reason);
        self.change(i, k, Retired, reason);
        self.slots.remove(k);
    }
    /// Withdraw a live shortcut and resume the caller's immutable source.
    pub fn decompose(&mut self, request: usize, id: usize, reason: &'static str) -> bool {
        if let Some(index) = self.index(id) {
            self.retire(request, index, reason);
            true
        } else {
            false
        }
    }
    pub fn offer(&mut self, r: Request, expected: u32, economic: bool) -> bool {
        if self.contains(r.id) || !r.workspace || !valid(r.path) {
            return false;
        }
        let search = propose(r.path, true);
        let winner = search.best().clone();
        let (d, c, v) = setup(&search);
        self.ledger.proposals += 1;
        self.ledger.discovery += d as u64;
        let gain = Economy {
            expected,
            ..Economy::default()
        }
        .projected(
            ticks(r.path),
            ticks(&winner.path),
            d + c + v + 2 * (ticks(&winner.path) + 1),
        );
        let candidate = Slot {
            id: r.id,
            revision: r.revision,
            path: r.path.to_vec(),
            winner,
            state: Proposed,
            successes: 0,
            gain,
        };
        self.slots.push_back(candidate);
        let k = self.slots.len() - 1;
        self.change(r.i, k, Proposed, "bounded search");
        self.change(r.i, k, Evaluating, "check gain and proof");
        if (economic && gain <= 0) || self.slots[k].winner.rules.is_empty() {
            self.change(r.i, k, Rejected, "no qualifying saving");
            self.slots.pop_back();
            return false;
        }
        self.ledger.build += c as u64;
        self.ledger.validation += v as u64;
        if !proof(r.path, &self.slots[k].winner) {
            self.change(r.i, k, Rejected, "invalid proof");
            self.slots.pop_back();
            return false;
        }
        self.change(r.i, k, Validated, "typed integer proof");
        self.change(r.i, k, Shadow, "require paired successes");
        if self.slots.len() > 4 {
            self.retire(r.i, 0, "capacity")
        }
        self.ledger.peak = self.ledger.peak.max(self.slots.len());
        true
    }
    fn original(&mut self, r: Request, x: u16) -> Option<u8> {
        self.ledger.serving += ticks(r.path) as u64;
        self.ledger.moved += 8 * r.path.len() as u64;
        execute(r.path, x)
    }
    pub fn dispatch(&mut self, r: Request, x: u16) -> Option<u8> {
        let Some(k) = self.index(r.id) else {
            return self.original(r, x);
        };
        let s = &self.slots[k];
        if !r.workspace || s.path != r.path {
            self.retire(r.i, k, "contract or resource");
            return self.original(r, x);
        }
        if s.revision != r.revision {
            if !r.conditional {
                self.retire(r.i, k, "revision");
                return self.original(r, x);
            }
            self.change(r.i, k, Suspended, "revision");
            self.ledger.validation += self.slots[k].winner.rules.len() as u64;
            if !proof(r.path, &self.slots[k].winner) {
                self.retire(r.i, k, "proof");
                return self.original(r, x);
            }
            self.slots[k].revision = r.revision;
            self.change(r.i, k, Validated, "reproved");
            self.change(r.i, k, Shadow, "new revision")
        } else if r.shift {
            self.change(r.i, k, Shadow, "distribution")
        }
        let s = &self.slots[k];
        self.ledger.stale +=
            u64::from(s.revision != r.revision || s.path != r.path || !r.workspace);
        let shadow = s.state == Shadow;
        let alt = ticks(&s.winner.path) + 1 + r.toll;
        let mut y = execute(&s.winner.path, x);
        self.ledger.moved += 8 * s.winner.path.len() as u64;
        if r.fault {
            y = y.map(|v| (v + 1) % 181)
        }
        if shadow {
            self.ledger.shadow += alt as u64
        } else {
            self.ledger.serving += alt as u64
        }
        // A synthetic fault must never escape through the unpaired path.
        if shadow || r.monitor || r.fault {
            let original = if shadow {
                self.original(r, x)
            } else {
                self.ledger.monitoring += ticks(r.path) as u64;
                self.ledger.moved += 8 * r.path.len() as u64;
                execute(r.path, x)
            };
            if y != original {
                self.ledger.fallbacks += 1;
                self.retire(r.i, k, "mismatch");
                return original;
            }
            if alt >= ticks(r.path) {
                self.retire(r.i, k, "price");
                return original;
            }
            if shadow {
                self.slots[k].successes += 1;
                if self.slots[k].successes >= 2 {
                    self.change(r.i, k, Active, "paired twice")
                }
                return original;
            }
        }
        y
    }
    pub fn storage(&self) -> usize {
        size_of::<Self>()
            + self.slots.capacity() * size_of::<Slot>()
            + self.log.capacity() * size_of::<Change>()
            + self
                .slots
                .iter()
                .map(|s| {
                    (s.path.capacity() + s.winner.path.capacity()) * size_of::<Op>()
                        + s.winner.rules.capacity() * size_of::<&str>()
                })
                .sum::<usize>()
            + self
                .log
                .iter()
                .map(|c| {
                    c.path.capacity() * size_of::<Op>() + c.rules.capacity() * size_of::<&str>()
                })
                .sum::<usize>()
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn bounded() {
        let mut b = Registry::default();
        let mut r = Request {
            i: 0,
            id: 0,
            path: &[Op::R],
            revision: 1,
            workspace: true,
            shift: false,
            conditional: true,
            monitor: false,
            toll: 0,
            fault: false,
        };
        for id in 0..9 {
            r.id = id;
            assert!(b.offer(r, 64, true));
            assert!(!b.offer(r, 64, true))
        }
        assert_eq!(b.slots.len(), 4);
        assert!(!b.contains(0));
        r.id = 22;
        r.path = &[Op::D];
        assert!(!b.offer(r, 64, true));
        r.path = &[Op::I];
        assert!(!b.offer(r, 64, true));
        assert_eq!(b.slots.len(), 4);
    }
}
