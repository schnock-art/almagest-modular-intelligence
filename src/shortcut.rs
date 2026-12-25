//! Finite angular dataflow. Only whole degrees enter and leave a path.
use serde::Serialize;
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, Serialize)]
pub enum Op {
    I,
    M,
    U,
    D,
    R,
    A(u8),
    F,
}
use Op::*;
pub type Path = Vec<Op>;
impl Op {
    pub fn ticks(self) -> u32 {
        match self {
            I => 1,
            M => 2,
            U | D => 3,
            R => 18,
            A(_) => 4,
            F => 38,
        }
    }
}
pub fn ticks(path: &[Op]) -> u32 {
    path.iter().map(|o| o.ticks()).sum()
}
pub fn valid(path: &[Op]) -> bool {
    let mut scaled = false;
    for op in path {
        match op {
            U if !scaled => scaled = true,
            D if scaled => scaled = false,
            U | D => return false,
            _ if scaled => return false,
            _ => (),
        }
    }
    !scaled && path.len() <= 16
}
pub fn execute(path: &[Op], x: u16) -> Option<u8> {
    if x > 180 || !valid(path) {
        return None;
    }
    let mut v = x as u32;
    let reconstruct = |y: u32| (y * y).isqrt();
    for &op in path {
        v = match op {
            I => v,
            M => 180 - v,
            U => v * 1000,
            D => v / 1000,
            R => reconstruct(v),
            A(k) => (v + k as u32) % 181,
            F => (reconstruct(v) + reconstruct(std::hint::black_box(v))) / 2,
        };
    }
    Some(v as u8)
}
pub fn decision(y: u8, h: u8, u: u8) -> u8 {
    if i32::from(y) + i32::from(u) < h.into() {
        1
    } else if i32::from(y) - i32::from(u) >= h.into() {
        2
    } else {
        0
    }
}
#[derive(Clone, Debug, Serialize)]
pub struct Event {
    pub path: Path,
    pub revision: u64,
    pub input: u16,
    pub output: Option<u8>,
    pub ns: u64,
    pub fallback: bool,
    pub correct: Option<bool>,
}
#[derive(Debug, Serialize)]
pub struct Opportunity {
    pub path: Path,
    pub revision: u64,
    pub calls: u32,
    pub repeats: u32,
    pub shared: bool,
    pub flags: Vec<&'static str>,
    pub ns: u64,
    pub moved: u64,
    pub failures: u32,
    pub fallback: u32,
    pub observed: u32,
    pub correct: u32,
    pub scan: u32,
    pub score: f64,
}
#[derive(Default)]
pub struct Trace {
    events: std::collections::VecDeque<Event>,
}
impl Trace {
    pub fn record(&mut self, e: Event) {
        if e.path.len() > 16 {
            return;
        }
        if self.events.len() == 256 {
            self.events.pop_front();
        }
        self.events.push_back(e);
    }
    pub fn bytes(&self) -> usize {
        size_of::<Self>()
            + self.events.capacity() * size_of::<Event>()
            + self
                .events
                .iter()
                .map(|e| e.path.capacity() * size_of::<Op>())
                .sum::<usize>()
    }
    pub fn rank(&self) -> Vec<Opportunity> {
        let mut rows: Vec<Opportunity> = vec![];
        let mut seen = std::collections::HashSet::new();
        for e in &self.events {
            let i = rows
                .iter()
                .position(|r| r.path == e.path && r.revision == e.revision)
                .unwrap_or_else(|| {
                    let mut flags = vec![];
                    if e.path.contains(&U) {
                        flags.extend(["conversion", "precision"])
                    }
                    if e.path.contains(&R) || e.path.contains(&F) {
                        flags.push("reconstruction")
                    }
                    if e.path.contains(&F) {
                        flags.push("duplicate branch")
                    }
                    if e.path.len() > 1 && valid(&e.path) {
                        flags.push("direct candidate")
                    }
                    rows.push(Opportunity {
                        path: e.path.clone(),
                        revision: e.revision,
                        calls: 0,
                        repeats: 0,
                        shared: false,
                        flags,
                        ns: 0,
                        moved: 0,
                        failures: 0,
                        fallback: 0,
                        observed: 0,
                        correct: 0,
                        scan: 0,
                        score: 0.,
                    });
                    rows.len() - 1
                });
            let r = &mut rows[i];
            r.calls += 1;
            r.repeats += u32::from(!seen.insert((i, e.input)));
            r.ns += e.ns;
            r.moved += 8 * e.path.len() as u64;
            r.failures += u32::from(e.output.is_none());
            r.fallback += e.fallback as u32;
            r.observed += e.correct.is_some() as u32;
            r.correct += u32::from(e.correct == Some(true));
            r.scan += 1 + e.path.len() as u32;
        }
        for i in 0..rows.len() {
            let shared = rows.iter().enumerate().any(|(j, b)| {
                i != j
                    && b.revision == rows[i].revision
                    && b.path
                        .iter()
                        .zip(&rows[i].path)
                        .next()
                        .is_some_and(|(x, y)| x == y)
            });
            let r = &mut rows[i];
            r.shared = shared;
            if shared {
                r.flags.push("shared prefix")
            }
            if r.repeats > 0 {
                r.flags.push("memo candidate")
            }
            let n = r.calls as f64;
            r.score = (n - n.sqrt()) * ticks(&r.path) as f64 - r.scan as f64;
        }
        rows.sort_by(|a, b| b.score.total_cmp(&a.score));
        rows
    }
}
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
pub enum Evidence {
    Exact,
    Conditional,
    Bounded(u8),
    Empirical,
    Unknown,
}
#[derive(Debug, Clone, Serialize)]
pub struct Proposal {
    pub path: Path,
    pub rules: Vec<&'static str>,
    pub evidence: Evidence,
}
#[derive(Debug, Serialize)]
pub struct Search {
    pub nodes: Vec<Proposal>,
    pub edges: usize,
    pub expanded: usize,
}
impl Search {
    pub fn best(&self) -> &Proposal {
        self.nodes.iter().min_by_key(|p| ticks(&p.path)).unwrap()
    }
}
pub fn propose(path: &[Op], analytical: bool) -> Search {
    let mut nodes = vec![Proposal {
        path: path.to_vec(),
        rules: vec![],
        evidence: if valid(path) {
            Evidence::Exact
        } else {
            Evidence::Unknown
        },
    }];
    let mut edges = 0;
    let mut expanded = 0;
    while valid(path) && expanded < nodes.len() && nodes.len() < 32 {
        let root = nodes[expanded].clone();
        expanded += 1;
        for i in 0..root.path.len() {
            let (count, to, rule) = match &root.path[i..] {
                [I, ..] => (1, None, "identity"),
                [U, D, ..] => (2, None, "scale round trip"),
                [M, M, ..] => (2, None, "inverse"),
                [F, ..] => (1, Some(R), "share reconstruction"),
                [R, ..] if analytical => (1, None, "integer reconstruction"),
                [A(a), A(b), ..] if analytical => {
                    (2, Some(A(((*a as u16 + *b as u16) % 181) as u8)), "fuse")
                }
                [M, A(k), M, ..] if analytical => (3, Some(A((181 - *k % 181) % 181)), "conjugate"),
                _ => continue,
            };
            edges += 1;
            let mut p = root.clone();
            p.path.splice(i..i + count, to);
            if !nodes.iter().any(|n| n.path == p.path) {
                p.rules.push(rule);
                nodes.push(p);
                if nodes.len() == 32 {
                    break;
                }
            }
        }
    }
    Search {
        nodes,
        edges,
        expanded,
    }
}
pub fn verify(a: &[Op], b: &[Op]) -> bool {
    valid(a)
        && valid(b)
        && (0..=181)
            .chain([u16::MAX])
            .all(|x| execute(a, x) == execute(b, x))
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn typed_rewrites() {
        assert_eq!(execute(&[U], 3), None);
        assert_eq!(execute(&[D], 4), None);
        for k in 0..=255 {
            let a = [M, A(k), M, U, D, F];
            let p = propose(&a, true);
            assert!(p.nodes.len() <= 32);
            for n in p.nodes {
                assert!(verify(&a, &n.path))
            }
        }
    }
}
#[derive(Debug, Clone, Copy, Serialize, PartialEq, Eq)]
pub enum Sampling {
    None,
    All,
    Fixed,
    Uncertain,
    Information,
}
#[derive(Default, Debug, Clone, Serialize)]
pub struct Economy {
    pub attempts: u32,
    pub samples: u32,
    pub expected: u32,
    pub toll: u32,
}
impl Economy {
    pub fn projected(&self, original: u32, alternative: u32, setup: u32) -> i64 {
        (original as i64 - alternative as i64 - 1 - self.toll as i64) * self.expected as i64
            - setup as i64
    }
    pub fn sample(&mut self, mode: Sampling, i: usize, original: u32, alternative: u32) -> bool {
        self.attempts += 1;
        let buy = match mode {
            Sampling::None => false,
            Sampling::All => true,
            Sampling::Fixed => i.is_multiple_of(8),
            Sampling::Uncertain => self.attempts <= 4 || self.attempts.is_multiple_of(32),
            Sampling::Information => {
                self.projected(original, alternative, 0)
                    > i64::from(1 + self.samples)
                        * (i64::from(original) + i64::from(alternative) + i64::from(self.toll))
            }
        };
        if buy {
            self.samples += 1;
        }
        buy
    }
}
pub fn proof(original: &[Op], candidate: &Proposal) -> bool {
    if !valid(original) || candidate.evidence != Evidence::Exact {
        return false;
    }
    let search = propose(original, true);
    let derived = search.best();
    derived.path == candidate.path && derived.rules == candidate.rules
}
pub fn setup(s: &Search) -> (u32, u32, u32) {
    let best = s.best();
    (
        (s.expanded + s.edges) as u32,
        (1 + best.path.len()) as u32,
        best.rules.len() as u32,
    )
}
