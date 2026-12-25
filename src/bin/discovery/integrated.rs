use crate::{
    graphs::graph,
    world::{draw, route, task},
};
use ami::{
    experience::History,
    m32,
    registry::{Registry, Request},
    reuse::{Cache, Mode},
    shortcut::{Op::*, *},
};
use serde_json::{Value, json};
use std::{
    collections::{HashSet, VecDeque},
    hint::black_box,
    time::Instant,
};

fn path(seed: u64, j: usize) -> Path {
    let k = A(1 + (draw(seed, 0, 20 + j) % 80) as u8);
    match j {
        6 => vec![R, M, A(17), M, U, D, F, k],
        7 => vec![k, F, M, M, A(11), I],
        _ => graph(seed, j),
    }
}
fn direct(p: &[Op]) -> (i32, i32) {
    let (mut a, mut b) = (1, 0);
    for op in p {
        match op {
            M => {
                a = -a;
                b = 180 - b
            }
            A(k) => b += *k as i32,
            _ => (),
        }
    }
    (a, b)
}
type Memo = ((usize, u64, u16), Option<u8>);

// Close the entire finite rewrite graph offline, even when a single
// operational search stops at 32 nodes. No results cross into dispatch.
fn offline_minimum(path: &[Op]) -> u64 {
    let mut todo = vec![path.to_vec()];
    let mut visited = HashSet::new();
    let mut cheapest = ticks(path);
    while let Some(p) = todo.pop() {
        if !visited.insert(p.clone()) {
            continue;
        }
        let s = propose(&p, true);
        cheapest = cheapest.min(ticks(&s.best().path));
        if s.expanded < s.nodes.len() {
            // Every one-step successor fits since paths have at most 16 ops.
            todo.extend(s.nodes.into_iter().skip(1).map(|n| n.path));
        }
    }
    cheapest.into()
}
#[derive(Default)]
struct Agent {
    registry: Registry,
    trace: Trace,
    seen: Vec<usize>,
    rent: u64,
    attempts: [u32; 8],
    gains: [i64; 8],
    useful: u32,
    finished: u32,
    first: Option<usize>,
}
impl Agent {
    fn sample(&mut self, r: Request, x: u16, y: Option<u8>, ns: u64) {
        self.registry.ledger.discovery += 1;
        if !self.seen.contains(&r.id) {
            self.seen.push(r.id)
        }
        self.trace.record(Event {
            input: x,
            path: r.path.to_vec(),
            revision: r.revision,
            ns,
            output: y,
            fallback: false,
            correct: None,
        });
    }
    fn discover(&mut self, r: Request, paths: &[Path], versions: &[u64], mode: &str) {
        let mut rows = self.trace.rank();
        self.registry.ledger.discovery += rows.iter().map(|r| u64::from(r.scan)).sum::<u64>();
        if mode == "unordered" {
            rows.sort_by_key(|row| self.seen.iter().position(|&j| paths[j] == row.path))
        }
        let mut offered = 0;
        for row in rows {
            if mode == "observe" || offered >= 2 {
                break;
            }
            let Some(&id) = self
                .seen
                .iter()
                .find(|&&j| paths[j] == row.path && versions[j] == row.revision)
            else {
                continue;
            };
            if self.registry.contains(id) || (mode != "unordered" && row.score <= 0.) {
                continue;
            }
            offered += 1;
            let expected = if mode == "nohistory" {
                1
            } else {
                row.calls * 8
            };
            let before = self.registry.ledger.total();
            let ok = self.registry.offer(
                Request {
                    id,
                    path: &paths[id],
                    revision: versions[id],
                    ..r
                },
                expected,
                mode != "unfiltered",
            );
            if ok {
                self.attempts[id] += 1;
                self.gains[id] = -((self.registry.ledger.total() - before) as i64);
            }
        }
        self.trace = Trace::default();
        self.seen.clear();
        self.rent += (0..8).filter(|&j| self.registry.contains(j)).count() as u64;
    }
    fn call(&mut self, r: Request, x: u16, mode: &str) -> Option<u8> {
        let active = self.registry.active(r.id);
        let before = self.registry.ledger.total();
        if active && mode == "replan" {
            let search = propose(r.path, true);
            let (d, c, v) = setup(&search);
            assert!(proof(r.path, search.best()));
            self.registry.ledger.discovery += d as u64;
            self.registry.ledger.build += c as u64;
            self.registry.ledger.validation += v as u64;
        }
        let now = Instant::now();
        let y = self.registry.dispatch(r, x);
        let spent = self.registry.ledger.total() - before;
        if self.registry.contains(r.id) || active {
            let delta = ticks(r.path) as i64 - spent as i64;
            self.gains[r.id] += delta;
            if active && delta > 0 {
                self.first.get_or_insert(r.i);
            }
        }
        if r.i % 256 < 32 {
            if !active {
                self.sample(r, x, y, now.elapsed().as_nanos() as u64)
            } else {
                self.registry.ledger.discovery += 1;
            }
        }
        y
    }
    fn account(&mut self, end: bool) {
        for j in 0..8 {
            if self.attempts[j] > 0 && (end || !self.registry.contains(j)) {
                self.finished += 1;
                self.useful += u32::from(self.gains[j] > 0);
                self.attempts[j] = 0;
            }
        }
    }
}
fn replay(seed: u64, mode: &str) -> (Value, Value) {
    let mut paths: Vec<_> = (0..8).map(|j| path(seed, j)).collect();
    let mut versions = [1; 8];
    let mut shifts = [false; 8];
    let mut memo: VecDeque<Memo> = VecDeque::new();
    let mut seen = HashSet::new();
    let mut compiled: [Option<(u64, Path)>; 8] = Default::default();
    let mut manual = [None; 8];
    let mut agent = Agent::default();
    let mut latency = vec![];
    let (mut cost, mut original, mut oracle, mut movement, mut bytes) =
        (0u64, 0u64, 0u64, 0u64, 0usize);
    let (mut errors, mut shadow_errors, mut abstain, mut hits) = (0, 0, 0, 0);
    let mut crossover = None;
    let mut growth = vec![];
    let mut savings = vec![];
    let mut cache = Cache::new(Mode::Exact, 8);
    let h = History::new(1);
    let (mut t, mut u) = task(seed, 0, "stationary");
    t.threshold = 90;
    t.budget = None;
    u.coverage = 0;
    u.latency = u16::MAX;
    let mut lower = [0; 8];
    let mut discovery_ns = 0u64;
    let mut phase = 0i64;
    for i in 0usize..1536 {
        if i == 512 {
            versions[1] += 1
        }
        if i == 768 {
            shifts.fill(true)
        }
        if i == 1024 {
            versions[6] += 1;
            lower[6] = 0;
            paths[6].push(M)
        }
        let idx = draw(seed, i, 1) % 16;
        let j = if i < 768 {
            [0, 0, 0, 0, 0, 1, 1, 1, 2, 2, 3, 4, 4, 5, 6, 7][idx]
        } else {
            [2, 2, 2, 2, 2, 2, 6, 6, 6, 6, 6, 7, 7, 4, 1, 3][idx]
        };
        let x = (draw(seed, i, 0) % if j == 4 { 4 } else { 181 }) as u16;
        let p = &paths[j];
        let rev = versions[j];
        let key = (j, rev, x);
        let old = ticks(p) as u64;
        let r = Request {
            i,
            id: j,
            path: p,
            revision: rev,
            workspace: true,
            shift: std::mem::take(&mut shifts[j]),
            conditional: true,
            monitor: mode == "all" || (mode != "silent" && i.is_multiple_of(8)),
            toll: if j == 7 && i >= 1280 { 100 } else { 0 },
            fault: false,
        };
        let now = Instant::now();
        let mut moved = 8 * p.len() as u64;
        let mut autonomous = false;
        let y = match mode {
            "original" => {
                cost += old;
                execute(p, x)
            }
            "first" | "aware" | "reuse" => {
                let mut c = route(0);
                c.cap.primary.floor = m32::Evidence::Guaranteed(2);
                c.cap.primary.revision = rev;
                c.cap.primary.source = j as u32;
                c.cap.primary.ticks = Some(old as u16);
                let chosen = if mode == "reuse" {
                    let (id, trace) = cache.choose(&[c], t, u, &h, 0);
                    cost += 1 + trace.replans as u64;
                    hits += trace.plans;
                    bytes = bytes.max(cache.bytes());
                    id
                } else {
                    let policy = if mode == "first" {
                        m32::Policy::First
                    } else {
                        m32::Policy::Aware
                    };
                    let plan = m32::plan(t, &[c.cap], policy);
                    bytes = bytes.max(plan.bytes());
                    cost += 1;
                    plan.selected
                };
                assert_eq!(chosen, Some(0));
                cost += old;
                execute(p, x)
            }
            "memo" => {
                cost += 1;
                if let Some((_, v)) = memo.iter().find(|(k, _)| *k == key) {
                    hits += 1;
                    moved = 1;
                    *v
                } else {
                    cost += 1 + old;
                    let v = execute(p, x);
                    if memo.len() == 64 {
                        memo.pop_front();
                    }
                    memo.push_back((key, v));
                    v
                }
            }
            "compiler" => {
                if compiled[j].as_ref().is_none_or(|(v, _)| *v != rev) {
                    let s = propose(p, true);
                    let (d, c, v) = setup(&s);
                    cost += (d + c + v) as u64;
                    assert!(proof(p, s.best()));
                    compiled[j] = Some((rev, s.best().path.clone()));
                }
                let q = &compiled[j].as_ref().unwrap().1;
                cost += 1 + ticks(q) as u64;
                moved = 8 * q.len() as u64;
                execute(q, x)
            }
            "manual" => {
                if manual[j].is_none_or(|(v, _)| v != rev) {
                    cost += p.len() as u64;
                    manual[j] = Some((rev, direct(p)))
                }
                let (a, b) = manual[j].unwrap().1;
                cost += 4;
                moved = 8;
                Some((a * x as i32 + b).rem_euclid(181) as u8)
            }
            "unsafe-shadow" => {
                cost += old + 1;
                let v = execute(p, x);
                shadow_errors += usize::from(v != Some(x as u8));
                v
            }
            _ => {
                autonomous = true;
                moved = 0;
                if i % 256 == 32 {
                    let begin = Instant::now();
                    agent.discover(r, &paths, &versions, mode);
                    discovery_ns += begin.elapsed().as_nanos() as u64;
                }
                let v = agent.call(r, x, mode);
                cost = agent.registry.ledger.total() + agent.rent;
                v
            }
        };
        black_box(y);
        latency.push(now.elapsed().as_nanos() as u64);
        // Audit and lower bound are outside policy timing and inaccessible at selection.
        if autonomous {
            agent.account(i == 1535);
            bytes = bytes.max(
                agent.registry.storage()
                    + agent.trace.bytes()
                    + agent.seen.capacity() * size_of::<usize>(),
            );
        }
        if mode == "compiler" {
            bytes = bytes.max(
                size_of_val(&compiled)
                    + compiled
                        .iter()
                        .flatten()
                        .map(|(_, v)| v.capacity() * size_of::<Op>())
                        .sum::<usize>(),
            )
        }
        if mode == "manual" {
            bytes = size_of_val(&manual)
        }
        if mode == "memo" {
            bytes = size_of_val(&memo) + memo.capacity() * size_of::<Memo>()
        }
        movement += moved;
        let reference = execute(p, x);
        errors += usize::from(y != reference);
        abstain += usize::from(y.is_some_and(|v| decision(v, 90, 2) == 0));
        original += old;
        if lower[j] == 0 {
            lower[j] = offline_minimum(p)
        }
        oracle += if seen.insert(key) {
            lower[j]
        } else {
            lower[j].min(1)
        };
        if cost < original {
            crossover.get_or_insert(i + 1);
        }
        if i % 256 == 255 {
            let gain = original as i64 - cost as i64;
            savings.push(gain - phase);
            phase = gain;
            growth.push((0..8).filter(|&id| agent.registry.contains(id)).count());
        }
    }
    latency.sort_unstable();
    let total = latency.iter().sum::<u64>();
    let timing = json!({"total":total,"p50":latency[768],"p95":latency[1459],"throughput":1536e9/total as f64,"discovery":discovery_ns});
    let l = &agent.registry.ledger;
    let row = json!({"cost":cost,"regret":cost as i64-oracle as i64,"oracle":oracle,"original":original,
 "errors":errors,"shadow_errors":shadow_errors,"abstain":abstain,"hits":hits,"movement":movement+l.moved,"bytes":bytes,
 "crossover":crossover,"first":agent.first,"useful":agent.useful,"finished":agent.finished,"growth":growth,
 "phase":savings,"rent":agent.rent,"ledger":l,"log":agent.registry.log});
    (row, timing)
}
pub fn run(seed: u64) -> Value {
    let mut rows = json!({});
    let mut timing = json!({});
    for name in [
        "original",
        "first",
        "aware",
        "reuse",
        "memo",
        "compiler",
        "manual",
        "auto",
        "unordered",
        "nohistory",
        "unfiltered",
        "observe",
        "silent",
        "all",
        "replan",
        "unsafe-shadow",
    ] {
        let (row, t) = replay(seed, name);
        rows[name] = row;
        timing[name] = t;
    }
    rows["timing"] = timing;
    rows
}
