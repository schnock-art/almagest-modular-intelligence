//! Bounded task-local cache. Dependencies are values, never registry-wide timestamps.
use crate::{experience::*, m32::Task};
use serde::Serialize;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
pub enum Mode {
    Fresh,
    Exact,
    Structure,
    Incremental,
    Adaptive,
}
#[derive(Default, Debug, Clone, Copy, Serialize, PartialEq, Eq)]
pub struct Trace {
    pub candidates: usize,
    pub admitted: usize,
    pub structural_hits: usize,
    pub score_hits: usize,
    pub plans: usize,
    pub replans: usize,
    pub evictions: usize,
    pub misses: usize,
    pub changed: usize,
    pub refreshed: usize,
    pub deferred: usize,
    pub epochs: usize,
}
#[derive(Clone, Debug, Serialize)]
pub struct Slot {
    pub route: Route,
    pub score: Result<Estimate, Block>,
}
#[derive(Clone, Debug, Serialize)]
struct Entry {
    task: Task,
    utility: Utility,
    epoch: u64,
    slots: Vec<Slot>,
    selected: Option<usize>,
}
#[derive(Clone, Debug, Serialize)]
pub struct Cache {
    mode: Mode,
    capacity: usize,
    entries: Vec<Entry>,
}
impl Cache {
    pub fn new(mode: Mode, capacity: usize) -> Self {
        assert!(capacity > 0);
        Self {
            mode,
            capacity,
            entries: vec![],
        }
    }
    pub fn bytes(&self) -> usize {
        size_of::<Self>()
            + self.entries.capacity() * size_of::<Entry>()
            + self
                .entries
                .iter()
                .map(|e| e.slots.capacity() * size_of::<Slot>())
                .sum::<usize>()
    }
    pub fn inspect(&self, t: Task, u: Utility) -> Option<&[Slot]> {
        self.entries
            .iter()
            .find(|e| e.task == t && e.utility == u)
            .map(|e| e.slots.as_slice())
    }
    pub fn choose(
        &mut self,
        rs: &[Route],
        t: Task,
        u: Utility,
        h: &History,
        epoch: u64,
    ) -> (Option<usize>, Trace) {
        let mut log = Trace {
            candidates: rs.len(),
            ..Trace::default()
        };
        if self.mode == Mode::Fresh {
            let ranking = rank(rs, t, u, h, Method::Shared);
            log.admitted = ranking.candidates.iter().filter(|v| v.is_ok()).count();
            log.replans = 1;
            return (ranking.selected, log);
        }
        let index = self
            .entries
            .iter()
            .position(|e| e.task == t && e.utility == u)
            .unwrap_or_else(|| {
                log.misses = 1;
                if self.entries.len() == self.capacity {
                    self.entries.remove(0);
                    log.evictions = 1;
                }
                self.entries.push(Entry {
                    task: t,
                    utility: u,
                    epoch,
                    slots: Vec::with_capacity(rs.len()),
                    selected: None,
                });
                self.entries.len() - 1
            });
        let e = &mut self.entries[index];
        log.epochs = usize::from(e.epoch != epoch);
        log.changed = if log.misses == 1 {
            0
        } else {
            e.slots.len().abs_diff(rs.len())
                + e.slots
                    .iter()
                    .zip(rs)
                    .filter(|(s, r)| s.route != **r)
                    .count()
        };
        let key = |r| Key::new(r, t, u, Method::Shared);
        let dirty = log.misses + log.changed + log.epochs != 0;
        if self.mode == Mode::Exact {
            if !dirty
                && e.slots
                    .iter()
                    .all(|s| s.score.is_err() || s.score.unwrap().evidence == h.get(key(s.route)))
            {
                log.plans = 1;
                log.structural_hits = rs.len();
                log.admitted = e.slots.iter().filter(|s| s.score.is_ok()).count();
                log.score_hits = log.admitted;
                return (e.selected, log);
            }
            log.refreshed = usize::from(!dirty);
            e.slots.clear();
        }
        let mut rerank = dirty || self.mode == Mode::Structure || self.mode == Mode::Exact;
        e.slots.truncate(rs.len());
        for (i, &route) in rs.iter().enumerate() {
            let unchanged = e.slots.get(i).is_some_and(|s| s.route == route);
            let k = key(route);
            if unchanged {
                log.structural_hits += 1;
                let Ok(old) = e.slots[i].score else { continue };
                log.admitted += 1;
                let now = h.get(k);
                let deferred = self.mode == Mode::Adaptive
                    && !dirty
                    && now.attempts > old.evidence.attempts
                    && now.attempts - old.evidence.attempts < 8;
                if self.mode != Mode::Structure
                    && log.epochs == 0
                    && (now == old.evidence || deferred)
                {
                    log.score_hits += 1;
                    log.deferred += usize::from(deferred);
                    continue;
                }
                log.refreshed += 1;
                e.slots[i].score = Ok(now.predict(k, u, Method::Shared));
                rerank = true;
            } else {
                let score = route
                    .admit(t, u)
                    .map(|()| h.get(k).predict(k, u, Method::Shared));
                log.admitted += usize::from(score.is_ok());
                let slot = Slot { route, score };
                if i < e.slots.len() {
                    e.slots[i] = slot
                } else {
                    e.slots.push(slot)
                }
            }
        }
        e.epoch = epoch;
        if rerank {
            log.replans = 1;
            e.selected = best(
                e.slots
                    .iter()
                    .enumerate()
                    .filter_map(|(i, s)| s.score.ok().map(|x| (i, x.score))),
            );
        } else {
            log.plans = 1;
        }
        (e.selected, log)
    }
}
