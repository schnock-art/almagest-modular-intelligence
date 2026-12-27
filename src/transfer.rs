//! A3 local transfer of author-defined, value-free A1 procedure references.
use crate::a1::{
    self, Edge, Graph, Node, Op, Request, Space, Truth, Unit, Value,
    math::{Data, Function},
};
use crate::memory::{Experience, Record, Scope, Space as Namespace, Store};
use serde::{Deserialize, Serialize};
use std::{
    collections::{BTreeMap, BTreeSet},
    time::Instant,
};
type Res<T> = Result<T, &'static str>;
const NS: Namespace = Namespace::Transfer;
#[derive(Clone, Copy, Debug, Serialize, Deserialize, Eq, PartialEq, Ord, PartialOrd)]
#[serde(rename_all = "snake_case")]
pub enum Goal {
    Closed,
    Route,
    Precedes,
    Member,
    Open,
}
#[derive(Clone, Copy, Debug, Serialize, Deserialize, Eq, PartialEq, Ord, PartialOrd)]
#[serde(rename_all = "snake_case")]
pub enum Recipe {
    Box,
    Chain,
    Order,
    Witness,
    Path,
    Clock,
    Set,
}
impl Recipe {
    pub fn goal(self) -> Goal {
        match self {
            Self::Path => Goal::Route,
            Self::Clock => Goal::Precedes,
            Self::Set => Goal::Member,
            _ => Goal::Closed,
        }
    }
}
#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Clause {
    pub goal: Goal,
    pub ports: Vec<i64>,
    pub units: Vec<String>,
    pub frames: Vec<u32>,
    pub links: Vec<[usize; 2]>,
    pub directed: bool,
    pub evidence: String,
    pub revision: u32,
    pub tag: String,
    pub identity: String,
}
#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Problem {
    pub observation: String,
    pub clauses: Vec<Clause>,
    pub budget: usize,
}
#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Source {
    pub id: String,
    pub recipe: Recipe,
    pub example: Clause,
}
#[derive(Serialize, Deserialize, Clone, Copy, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum Method {
    Compiler,
    Authored,
    Identity,
    Typed,
    Metadata,
    Structural,
    Constraint,
    Hybrid,
    Economy,
}
#[derive(Serialize)]
pub struct Mapping {
    pub permutation: Vec<usize>,
    pub canonical: Vec<i64>,
}

fn dimension(u: &str) -> Res<(&'static str, i64)> {
    Ok(match u {
        "mm" => ("length", 1),
        "cm" => ("length", 10),
        "ms" => ("time", 1),
        "s" => ("time", 1000),
        "px" => ("pixel", 1),
        "count" => ("count", 1),
        "node" => ("node", 1),
        "symbol" => ("symbol", 1),
        _ => return Err("unknown unit"),
    })
}
fn map(c: &Clause, authored: bool) -> Res<Mapping> {
    if c.revision != 1 {
        return Err("revision");
    }
    let n = c.ports.len();
    if n == 0 || n > 64 || c.units.len() != n || c.frames.len() != n {
        return Err("missing input");
    }
    if c.evidence.is_empty() {
        return Err("missing evidence");
    }
    if c.frames.iter().any(|f| *f != c.frames[0]) {
        return Err("frame");
    }
    let dim = dimension(&c.units[0])?.0;
    let mut data = vec![];
    for (x, u) in c.ports.iter().zip(&c.units) {
        let (d, m) = dimension(u)?;
        if d != dim {
            return Err("dimension");
        }
        data.push(
            x.checked_mul(m)
                .filter(|v| v.unsigned_abs() <= 1000000)
                .ok_or("range")?,
        );
    }
    if !c.directed {
        return Err("direction");
    }
    let mut perm: Vec<_> = (0..n).collect();
    match c.goal {
        Goal::Open => return Err("boundary"),
        Goal::Closed => {
            if n != 3 || c.links.len() != 2 || !matches!(dim, "pixel" | "length" | "time" | "count")
            {
                return Err("shape");
            }
            // Unify directed incidence with the two inequalities, never sort by value.
            let mut found = None;
            for p in [
                [0, 1, 2],
                [0, 2, 1],
                [1, 0, 2],
                [1, 2, 0],
                [2, 0, 1],
                [2, 1, 0],
            ] {
                if authored && p != [0, 1, 2] {
                    continue;
                }
                if c.links.contains(&[p[0], p[1]]) && c.links.contains(&[p[1], p[2]]) {
                    if found.is_some() {
                        return Err("ambiguous");
                    }
                    found = Some(p);
                }
            }
            perm = found.ok_or("unmatched incidence")?.to_vec();
            if data[perm[0]] > data[perm[2]] {
                return Err("inverted bounds");
            }
        }
        Goal::Route => {
            if dim != "node"
                || n != 3
                || !(1..=16).contains(&data[2])
                || data[..2].iter().any(|v| *v < 0 || *v >= data[2])
                || c.links.len() > 240
                || c.links.iter().flatten().any(|&v| v >= data[2] as usize)
            {
                return Err("graph");
            }
        }
        Goal::Precedes => {
            if dim != "time"
                || n != 4
                || !c.links.is_empty()
                || data[0] > data[1]
                || data[2] > data[3]
            {
                return Err("clock");
            }
        }
        Goal::Member => {
            if dim != "symbol" || n < 2 || !c.links.is_empty() {
                return Err("symbols");
            }
        }
    }
    Ok(Mapping {
        canonical: perm.iter().map(|&i| data[i]).collect(),
        permutation: perm,
    })
}
fn build(ops: &mut Vec<Op>, c: &Clause, m: &Mapping, r: Recipe) -> Res<usize> {
    if r.goal() != c.goal {
        return Err("semantic role");
    }
    let v = &m.canonical;
    let i = ops.len();
    let input = |data| Op::Input { data };
    let math = |function, args: Vec<usize>| Op::Math { function, args };
    match r {
        Recipe::Box => {
            // Order-preserving embedding into a private one-dimensional pixel lattice.
            let space = Space {
                unit: Unit::Pixel,
                frame: 81,
            };
            ops.extend([
                Op::Region {
                    space,
                    lo: [v[0], 0],
                    hi: [v[2], 0],
                },
                Op::Point {
                    space,
                    xy: [v[1], 0],
                },
                Op::Contains {
                    region: i,
                    point: i + 1,
                },
            ]);
        }
        Recipe::Chain => {
            let range = v.iter().max().unwrap() - v.iter().min().unwrap();
            if range >= 16 {
                return Err("graph extent");
            }
            let node = |x: i64| Node((x - v.iter().min().unwrap()) as u8);
            let edges = (0..range as u8)
                .map(|j| Edge {
                    from: Node(j),
                    to: Node(j + 1),
                })
                .collect();
            ops.push(Op::Graph {
                graph: Graph {
                    nodes: range as u8 + 1,
                    directed: true,
                    edges,
                },
            });
            for (j, w) in v.windows(2).enumerate() {
                ops.push(Op::Path {
                    graph: i,
                    from: node(w[0]),
                    to: node(w[1]),
                });
                ops.push(Op::Reachable {
                    path: i + 1 + 2 * j,
                });
            }
            ops.push(Op::And { a: i + 2, b: i + 4 });
        }
        Recipe::Order => {
            for &x in v {
                ops.push(input(Data::Rational([x, 1])))
            }
            ops.extend([
                math(Function::RatLess, vec![i + 1, i]),
                math(Function::RatLess, vec![i + 2, i + 1]),
                Op::Or { a: i + 3, b: i + 4 },
                Op::Not { a: i + 5 },
            ]);
        }
        Recipe::Witness | Recipe::Set => {
            let (mut domain, a, b) = if r == Recipe::Set {
                (v[1..].to_vec(), v[0], v[0])
            } else {
                (vec![v[1]], v[0], v[2])
            };
            domain.sort_unstable();
            domain.dedup();
            ops.extend([
                input(Data::Domain(domain)),
                input(Data::Polynomial(vec![[a * b, 1], [-a - b, 1], [1, 1]])),
                math(Function::Exists, vec![i, i + 1]),
            ]);
        }
        Recipe::Clock => {
            ops.extend([
                input(Data::Span([v[0], v[1]])),
                input(Data::Span([v[2], v[3]])),
                math(Function::Before, vec![i, i + 1]),
            ]);
        }
        Recipe::Path => {
            let edges = c
                .links
                .iter()
                .map(|[a, b]| Edge {
                    from: Node(*a as u8),
                    to: Node(*b as u8),
                })
                .collect();
            ops.extend([
                Op::Graph {
                    graph: Graph {
                        nodes: v[2] as u8,
                        directed: true,
                        edges,
                    },
                },
                Op::Path {
                    graph: i,
                    from: Node(v[0] as u8),
                    to: Node(v[1] as u8),
                },
                Op::Reachable { path: i + 1 },
            ]);
        }
    }
    Ok(ops.len() - 1)
}
fn independent(g: Goal) -> Res<Recipe> {
    match g {
        Goal::Closed => Ok(Recipe::Box),
        Goal::Route => Ok(Recipe::Path),
        Goal::Precedes => Ok(Recipe::Clock),
        Goal::Member => Ok(Recipe::Set),
        _ => Err("unsupported"),
    }
}

fn shape(c: &Clause) -> [usize; 3] {
    if c.links.len() > 240 {
        return [0; 3];
    }
    let mut joins = 0;
    for e in &c.links {
        if c.links.iter().any(|f| f[0] == e[1]) {
            joins += 1
        }
    }
    [c.ports.len(), c.links.len(), joins]
}
#[derive(Serialize)]
pub struct Candidate {
    pub id: String,
    pub recipe: Recipe,
    pub support: usize,
    pub rejected: Option<&'static str>,
}
#[derive(Serialize)]
pub struct Trace {
    pub choices: Vec<Recipe>,
    pub maps: Vec<Mapping>,
    pub candidates: Vec<Vec<Candidate>>,
    pub steps: usize,
    pub answer: Truth,
    pub times: [u128; 5],
    pub reused: usize,
}
pub struct Bank {
    store: Store,
    index: BTreeMap<[usize; 3], Vec<String>>,
}
impl Bank {
    pub fn new() -> Self {
        Self {
            store: Store::new(NS, 100_000, 128_000_000),
            index: BTreeMap::new(),
        }
    }
    pub fn acquire(&mut self, s: &Source) -> Res<Truth> {
        let before = Instant::now();
        let c = &s.example;
        let mapped = map(c, false)?;
        let mut steps = vec![];
        build(&mut steps, c, &mapped, s.recipe)?;
        let r = Request {
            schema: "ami.a11.v1".into(),
            domain: "typed.v1".into(),
            observation: c.evidence.clone(),
            steps,
        };
        let plan = a1::plan(&r).map_err(|_| "source plan")?;
        let out = plan.execute().map_err(|_| "source execution")?;
        let Value::Truth(answer) = out.answer() else {
            return Err("source output");
        };
        self.insert(s, true, before.elapsed().as_nanos() as u64)?;
        Ok(answer)
    }
    pub fn reject(&mut self, s: &Source) -> Res<()> {
        if map(&s.example, false).is_ok() {
            return Err("not a negative");
        }
        self.insert(s, false, 0)
    }
    fn insert(&mut self, s: &Source, valid: bool, cost_ns: u64) -> Res<()> {
        let c = &s.example;
        let shape = shape(c);
        let r = Record {
            id: s.id.clone(),
            source: c.evidence.clone(),
            created: 0,
            observed: 0,
            expires: 2,
            cost_ns,
            scope: Scope {
                workload: c.identity.clone(),
                implementation: "a3.1".into(),
                hardware: "cpu".into(),
                frame: "local".into(),
                units: c.units.first().ok_or("unit")?.clone(),
            },
            data: Experience::Association {
                recipe: s.recipe,
                shape,
                tag: c.tag.clone(),
                accepted: valid,
            },
            dependencies: Default::default(),
        };
        self.store.put(NS, r, None).map_err(|_| "store")?;
        self.index.entry(shape).or_default().push(s.id.clone());
        Ok(())
    }
    pub fn stats(&self) -> [usize; 2] {
        self.store.stats()
    }
    pub fn snapshot(&self) -> Vec<u8> {
        self.store.snapshot()
    }
    pub fn load(blob: &[u8]) -> Res<Self> {
        let store = Store::restore(NS, blob).map_err(|_| "restore")?;
        let mut index: BTreeMap<[usize; 3], Vec<String>> = BTreeMap::new();
        for id in store.ids(NS).unwrap() {
            let e = store.inspect(NS, id).unwrap();
            let Experience::Association { shape, .. } = e.record.data else {
                return Err("unapproved memory");
            };
            index.entry(shape).or_default().push(id.to_string());
        }
        Ok(Self { store, index })
    }
    /// Source-only ablation, greedily admit a key-ordered prefix up to a common ceiling.
    pub fn limited(&self, bytes: usize, ns: u64) -> Self {
        let mut bank = Self::new();
        let mut spent = 0u64;
        for id in self.store.ids(NS).unwrap() {
            let r = &self.store.inspect(NS, id).unwrap().record;
            if bank.stats()[1] + r.size() > bytes || spent.saturating_add(r.cost_ns) > ns {
                break;
            }
            if let Experience::Association { shape, .. } = r.data {
                bank.store.put(NS, r.clone(), None).unwrap();
                bank.index.entry(shape).or_default().push(id.to_string());
                spent += r.cost_ns;
            }
        }
        bank
    }
    pub fn discover(&self, c: &Clause, how: Method) -> Res<Vec<Candidate>> {
        if matches!(how, Method::Compiler | Method::Authored | Method::Economy) {
            return Ok(vec![]);
        }
        if c.links.len() > 240 {
            return Err("link limit");
        }
        let sig = shape(c);
        let unit = c.units.first().ok_or("missing unit")?;
        let mut votes: BTreeMap<Recipe, BTreeSet<&str>> = BTreeMap::new();
        let mut picks: BTreeMap<Recipe, &str> = BTreeMap::new();
        let indexed = how == Method::Hybrid;
        let ids: Vec<_> = if indexed {
            self.index
                .get(&sig)
                .into_iter()
                .flatten()
                .map(String::as_str)
                .collect()
        } else {
            self.store.ids(NS).unwrap()
        };
        for id in ids {
            let e = self.store.inspect(NS, id).unwrap();
            let r = &e.record;
            let Experience::Association {
                recipe,
                shape,
                tag,
                accepted,
            } = &r.data
            else {
                continue;
            };
            let keep = match how {
                Method::Identity => r.scope.workload == c.identity,
                Method::Typed => shape[0] == sig[0] && r.scope.units == *unit,
                Method::Metadata => *tag == c.tag,
                Method::Structural => *shape == sig,
                Method::Constraint | Method::Hybrid => {
                    *shape == sig && *accepted && recipe.goal() == c.goal
                }
                _ => false,
            };
            if !keep {
                continue;
            }
            votes.entry(*recipe).or_default().insert(&r.source);
            let old = picks.entry(*recipe).or_insert(id);
            if id < *old {
                *old = id
            }
        }
        let mut ret = Vec::new();
        for (recipe, id) in picks {
            let r = &self.store.inspect(NS, id).unwrap().record;
            let status = if self.store.retrieve(NS, id, &r.scope, 1).is_err()
                || r.scope.implementation != "a3.1"
                || r.scope.hardware != "cpu"
            {
                Some("stale source")
            } else if !matches!(r.data, Experience::Association { accepted: true, .. }) {
                Some("rejected source")
            } else if recipe.goal() != c.goal {
                Some("semantic mismatch")
            } else {
                None
            };
            ret.push(Candidate {
                id: id.into(),
                recipe,
                support: votes[&recipe].len(),
                rejected: status,
            });
        }
        ret.sort_by_key(|x| (std::cmp::Reverse(x.support), x.recipe));
        Ok(ret)
    }
    pub fn solve(&self, p: &Problem, how: Method) -> Res<Trace> {
        if p.clauses.is_empty() || p.clauses.len() > 4 {
            return Err("clause limit");
        }
        let mut evidence = BTreeSet::new();
        let mut ops = vec![];
        let mut choices = vec![];
        let mut maps = vec![];
        let mut candidates = vec![];
        let mut last = None;
        let mut times = [0; 5];
        let mut reused = 0;
        for c in &p.clauses {
            if !evidence.insert(&c.evidence) {
                return Err("repeated evidence");
            }
            let start = Instant::now();
            let mut proposals = self.discover(c, how)?;
            times[0] += start.elapsed().as_nanos();
            let start = Instant::now();
            let m = map(c, how == Method::Authored)?;
            times[1] += start.elapsed().as_nanos();
            let start = Instant::now();
            let mut selected = None;
            for candidate in &mut proposals {
                if candidate.rejected.is_some() {
                    continue;
                }
                let old_len = ops.len();
                match build(&mut ops, c, &m, candidate.recipe) {
                    Ok(_) if ops.len() + usize::from(last.is_some()) <= p.budget => {
                        selected = Some(candidate.recipe);
                        reused += 1;
                        break;
                    }
                    Ok(_) => candidate.rejected = Some("budget"),
                    Err(e) => candidate.rejected = Some(e),
                }
                ops.truncate(old_len);
            }
            let chosen = selected.unwrap_or(independent(c.goal)?);
            let idx = if selected.is_some() {
                ops.len() - 1
            } else {
                build(&mut ops, c, &m, chosen)?
            };
            if let Some(a) = last {
                ops.push(Op::And { a, b: idx })
            }
            if ops.len() > p.budget {
                return Err("budget");
            }
            last = Some(ops.len() - 1);
            choices.push(chosen);
            maps.push(m);
            candidates.push(proposals);
            times[2] += start.elapsed().as_nanos();
        }
        let req = Request {
            schema: "ami.a11.v1".into(),
            domain: "typed.v1".into(),
            observation: p.observation.clone(),
            steps: ops,
        };
        let start = Instant::now();
        let plan = a1::plan(&req).map_err(|_| "invalid A1 plan")?;
        times[3] = start.elapsed().as_nanos();
        let start = Instant::now();
        let receipt = plan.execute().map_err(|_| "A1 execution")?;
        let Value::Truth(answer) = receipt.answer() else {
            return Err("type");
        };
        if receipt.observation != p.observation {
            return Err("provenance");
        }
        times[4] = start.elapsed().as_nanos();
        Ok(Trace {
            choices,
            maps,
            candidates,
            answer,
            steps: req.steps.len(),
            times,
            reused,
        })
    }
}
impl Default for Bank {
    fn default() -> Self {
        Self::new()
    }
}

/// Specialised benchmark control, limited to a single closed relation.
pub fn direct(p: &Problem) -> Res<bool> {
    if p.clauses.len() != 1
        || p.clauses[0].goal != Goal::Closed
        || p.budget < 3
        || p.observation.is_empty()
        || p.clauses[0].evidence.is_empty()
    {
        return Err("direct scope");
    }
    let m = map(&p.clauses[0], false)?;
    let v = m.canonical;
    Ok((v[0]..=v[2]).contains(&v[1]))
}
