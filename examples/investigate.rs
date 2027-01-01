// SPDX-License-Identifier: MPL-2.0
//! Offline I6 lab. One JSON array of jobs per line.
use serde::{Deserialize, Serialize};
use std::{
    collections::HashSet,
    io::{self, BufRead},
    time::Instant,
};
type X = Vec<usize>;
struct R(u64);
impl R {
    fn n(&mut self, k: usize) -> usize {
        self.0 = self.0.wrapping_add(0x9e3779b97f4a7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
        ((z ^ (z >> 31)) % k as u64) as usize
    }
    fn row(&mut self, n: usize) -> X {
        (0..n).map(|_| self.n(10)).collect()
    }
}
#[derive(Deserialize, Serialize)]
struct Job {
    seed: u64,
    d: usize,
    p: usize,
    n: usize,
    rate: usize,
    policy: String,
    budget: usize,
    source: String,
    heavy: bool,
    cap: usize,
    trace: bool,
}
#[derive(Default, Serialize)]
struct Ledger {
    proposals: usize,
    invalid: usize,
    duplicate: usize,
    inaccessible: usize,
    models: usize,
    observed: usize,
    units: usize,
    uninformative: usize,
    checks: usize,
    served: usize,
    mode: [usize; 3],
    forecasts: usize,
    errors: usize,
    brier: f64,
    missed: usize,
    needless: usize,
    ns: u64,
}
#[derive(Serialize)]
struct Step {
    x: X,
    reason: String,
    predicted: i64,
    reported: i64,
    independent: i64,
    remaining: usize,
    units: usize,
}
#[derive(Serialize)]
struct ResultRow {
    ledger: Ledger,
    encounter: usize,
    recognized: usize,
    expanded: usize,
    rule: Option<Rule>,
    remaining: usize,
    validation: usize,
    correct: usize,
    recovered: bool,
    internal: usize,
    accurate: usize,
    confidence: f64,
    steps: Vec<Step>,
    witnesses: Vec<Step>,
    fingerprint: u64,
}
// Public analytical models. Petal area proxy, reachable prefix, clipped
// allocation and a leaky store. The sensor below executes the processes.
fn predict(d: usize, x: &[usize]) -> i64 {
    let v = match d {
        0 => x[..3].iter().map(|a| (a + 1).pow(2)).sum(),
        1 => x[..3].iter().take_while(|a| **a > 1).count(),
        2 => x[0].min(x[1] + x[2]),
        _ => (x[0] + x[1]).saturating_sub(x[2]),
    };
    v as i64
}
fn revised(d: usize, x: &[usize], event: bool) -> i64 {
    let y = predict(d, x);
    if !event {
        return y;
    }
    match d {
        0 => y - ((x[0] + 1).pow(2) as i64) + (x[0] + 2).pow(2) as i64,
        1 => -1,
        2 => y + 1 + x[2] as i64,
        _ => -y - 1,
    }
}
fn sensor(d: usize, x: &[usize]) -> i64 {
    let mut v = 0;
    match d {
        0 => {
            for a in &x[..3] {
                for k in 0..=*a {
                    v += 2 * k + 1
                }
            }
        }
        1 => {
            let mut reachable = [true, false, false, false];
            for i in 0..3 {
                reachable[i + 1] = reachable[i] && x[i] >= 2
            }
            v = reachable.iter().filter(|a| **a).count() - 1
        }
        2 => {
            for k in 0..x[0] {
                if k < x[1] || k.saturating_sub(x[1]) < x[2] {
                    v += 1
                }
            }
        }
        _ => {
            for a in &x[..2] {
                v += a
            }
            for _ in 0..x[2] {
                v = v.saturating_sub(1)
            }
        }
    };
    v as i64
}
#[derive(Clone, Debug, Serialize)]
enum Rule {
    All(Vec<(usize, usize)>),
    Sum(usize, usize),
    Equal(usize, usize),
    Cycle(usize),
    Sequence(usize),
    Linked(usize, bool),
}
impl Rule {
    fn fires(&self, x: &[usize]) -> bool {
        match self {
            Self::All(t) => t.iter().all(|&(i, v)| x[i] == v),
            Self::Sum(i, j) => x[*i] + x[*j] == 17,
            Self::Equal(i, j) => x[*i] == x[*j],
            Self::Cycle(i) => x[*i..*i + 3].iter().all(|v| *v >= 6),
            Self::Linked(i, seq) => {
                x[*i] == x[i + 3]
                    && if *seq {
                        Self::Sequence(*i).fires(x)
                    } else {
                        Self::Cycle(*i).fires(x)
                    }
            }
            Self::Sequence(i) => x[*i] < 3 && x[i + 1] >= 7 && x[i + 2] < 3,
        }
    }
}
// Recruit a grammar only upon a reported contradiction. Enumerate only
// predicates explaining its positive witness, without access to the cause.
fn expand(x: &[usize]) -> Vec<Rule> {
    let mut out = vec![];
    for i in 3..x.len() {
        out.push(Rule::All(vec![(i, x[i])]));
        if i + 3 < x.len() {
            out.extend([Rule::Linked(i, true), Rule::Linked(i, false)])
        }
        if i + 2 < x.len() {
            out.extend([Rule::Cycle(i), Rule::Sequence(i)])
        }
        for j in i + 1..x.len() {
            out.extend([
                Rule::Equal(i, j),
                Rule::Sum(i, j),
                Rule::All(vec![(i, x[i]), (j, x[j])]),
            ]);
            for k in j + 1..x.len() {
                out.push(Rule::All(vec![(i, x[i]), (j, x[j]), (k, x[k])]))
            }
        }
    }
    out.retain(|h| h.fires(x));
    out
}
struct World {
    p: usize,
    d: usize,
    idx: X,
    val: X,
    rate: usize,
}
impl World {
    fn new(j: &Job) -> Self {
        let mut r = R(j.seed ^ 938111);
        let mut idx: X = (3..j.n).collect();
        for i in 0..3 {
            let k = i + r.n(idx.len() - i);
            idx.swap(i, k)
        }
        if matches!(j.p, 5 | 10) {
            idx[0] = 3 + r.n(j.n - 5)
        }
        if j.p >= 13 {
            idx[0] = 3 + r.n(j.n - 6)
        }
        let mut val = r.row(3);
        if j.p == 1 {
            val[0] = 9
        }
        Self {
            p: j.p,
            d: j.d,
            idx,
            val,
            rate: j.rate,
        }
    }
    fn event(&self, x: &[usize]) -> bool {
        let [i, j, k] = self.idx[..3] else {
            unreachable!()
        };
        match self.p {
            0 | 7 | 8 => false,
            2 => x[i] == self.val[0] && x[j] == self.val[1],
            3 => [x[i], x[j], x[k]] == self.val[..],
            4 => matches!((x[i], x[j]), (8, 9) | (9, 8)),
            5 | 13 => {
                let mut edges = [[false; 3]; 3];
                for a in 0..3 {
                    edges[a][(a + 1) % 3] = x[i + a] > 5
                }
                for mid in 0..3 {
                    for a in 0..3 {
                        for b in 0..3 {
                            edges[a][b] |= edges[a][mid] && edges[mid][b]
                        }
                    }
                }
                edges[0][0] && (self.p == 5 || x[i + 3] == x[i])
            }
            9 => x[i].abs_diff(x[j]) == 0,
            10 | 14 => {
                let mut state = 0;
                for a in &x[i..i + 3] {
                    state = match (state, a) {
                        (0, 0..=2) => 1,
                        (1, 7..=9) => 2,
                        (2, 0..=2) => 3,
                        _ => 0,
                    }
                }
                state == 3 && (self.p == 10 || x[i + 3] == x[i])
            }
            _ => x[i] == self.val[0],
        }
    }
    fn sample(&self, r: &mut R, n: usize, hit: bool) -> X {
        let mut x = r.row(n);
        if matches!(self.p, 0 | 7 | 8) {
            return x;
        }
        if hit && matches!(self.p, 1..=3 | 6 | 11 | 12) {
            for a in 0..if self.p <= 3 { self.p } else { 1 } {
                x[self.idx[a]] = self.val[a]
            }
        }
        while self.event(&x) != hit {
            x = r.row(n)
        }
        x
    }
    fn read(&self, x: &[usize], r: &mut R, heavy: bool) -> (i64, bool) {
        let hit = match self.p {
            7 => false, // sealed channel held at its historical value
            8 => r.n(self.rate) == 0,
            _ => self.event(x),
        };
        let mut y = sensor(self.d, x);
        if heavy {
            // Repeat exact reconstruction at the requested sensor redundancy.
            for _ in 0..(128 + 32 * x[0]) {
                assert_eq!(
                    std::hint::black_box(sensor(self.d, std::hint::black_box(x))),
                    y
                )
            }
        }
        if hit {
            y += match self.d {
                0 => 2 * x[0] as i64 + 3,
                1 => -(y + 1),
                2 => x[2] as i64 + 1,
                _ => -(2 * y + 1),
            }
        }
        (y, hit)
    }
}
fn random_candidate(r: &mut R, n: usize) -> X {
    r.row(n)
}
fn candidate(method: &str, t: usize, n: usize, r: &mut R, history: &[(X, bool)]) -> X {
    let mut x = random_candidate(r, n);
    match method {
        "strata" => {
            for (i, v) in x.iter_mut().enumerate() {
                let mut strata = R((t / 10 * 1000 + i) as u64);
                let mut levels: X = (0..10).collect();
                for k in 1..10 {
                    levels.swap(k, strata.n(k + 1))
                }
                *v = levels[t % 10]
            }
        }
        "boundary" => {
            for v in &mut x {
                *v = [0, 1, 8, 9][r.n(4)]
            }
        }
        "irrelevant" => {
            x.fill(4);
            x[3 + t % (n - 3)] = [9, 0, 8, 1, 7, 2, 6, 3, 5, 4][t / (n - 3) % 10]
        }
        "pair" | "triple" => {
            let u = (t * 137) % 1331;
            let a = u % 11;
            let b = u / 11 % 11;
            let c = if method == "triple" { u / 121 % 11 } else { 0 };
            for (i, v) in x.iter_mut().enumerate() {
                let col = i % 11;
                *v = ((a + b * col + c * col * col) % 11) % 10
            }
        }
        "constraint" => {
            let i = 3 + t % (n - 3);
            let j = 3 + (t + 1) % (n - 3);
            x[i] = 8;
            x[j] = 9
        }
        "mutation" | "property" if !history.is_empty() => {
            let parent = if method == "property" {
                history
                    .iter()
                    .rev()
                    .find(|a| a.1)
                    .unwrap_or(&history[r.n(history.len())])
            } else {
                &history[r.n(history.len())]
            };
            x.clone_from(&parent.0);
            x[r.n(n)] = r.n(11)
        }
        "enumerate" => {
            for (i, v) in x.iter_mut().skip(3).enumerate() {
                *v = t / 10usize.saturating_pow(i as u32) % 10
            }
        }
        _ => (),
    };
    x
}
#[allow(clippy::too_many_arguments)]
fn select(
    method: &str,
    t: usize,
    n: usize,
    d: usize,
    r: &mut R,
    hist: &[(X, bool)],
    rules: &[Rule],
    l: &mut Ledger,
) -> (X, String) {
    let m = match method {
        "ami" if rules.len() > 1 => "disagree",
        "ami" if rules.len() == 1 => "property",
        "ami" if t.is_multiple_of(4) => "boundary",
        "ami" if t % 4 == 1 => "irrelevant",
        "ami" => "coverage",
        _ => method,
    };
    let mut best: Option<(usize, X)> = None;
    let pool = if matches!(
        m,
        "coverage" | "novelty" | "disagree" | "tree" | "sensitivity" | "impact" | "uncertainty"
    ) {
        12
    } else {
        1
    };
    for k in 0..pool {
        let mut x = candidate(m, t, n, r, hist);
        if m == "disagree"
            && k < 6
            && rules.len() > 1
            && let Some((z, _)) = hist.iter().find(|(_, b)| *b)
        {
            for i in 3..n {
                if r.n(2) == 0 {
                    x[i] = z[i]
                }
            }
        }
        l.proposals += 1;
        let split = || {
            let yes = rules.iter().filter(|h| h.fires(&x)).count();
            yes.min(rules.len() - yes)
        };
        let score = match m {
            "coverage" => x
                .iter()
                .enumerate()
                .filter(|(i, v)| !hist.iter().any(|(y, _)| y[*i] == **v))
                .count(),
            "novelty" => hist
                .iter()
                .map(|(y, _)| x.iter().zip(y).filter(|(a, b)| a != b).count())
                .min()
                .unwrap_or(0),
            "disagree" => {
                l.models += rules.len();
                split()
            }
            "uncertainty" => {
                l.models += rules.len();
                if rules.is_empty() {
                    0
                } else {
                    split() * 100 / rules.len()
                }
            }
            "tree" => {
                let mut gain = 0;
                let mut impurity = usize::MAX;
                for i in 3..n {
                    let mut leaves = [[0usize; 2]; 10];
                    let mut count = [0usize; 2];
                    for (y, b) in hist {
                        leaves[y[i]][*b as usize] += 1;
                        if y[i] == x[i] {
                            count[*b as usize] += 1
                        }
                    }
                    let risk = leaves
                        .iter()
                        .map(|[a, b]| 1000 * a * b / (a + b).max(1))
                        .sum();
                    if risk < impurity {
                        impurity = risk;
                        gain = (count[0].min(count[1]) + 1) * 100 / (2 + count[0] + count[1])
                    }
                }
                l.models += 1;
                gain
            }
            "sensitivity" => {
                let mut z = x.clone();
                z[0] = (z[0] + 1) % 10;
                l.models += 2;
                predict(d, &x).abs_diff(predict(d, &z)) as usize
            }
            "impact" => {
                l.models += 1;
                predict(d, &x) as usize
            }
            _ => 0,
        };
        if k == 0 || score > best.as_ref().unwrap().0 {
            best = Some((score, x))
        }
    }
    (best.unwrap().1, m.into())
}

// Evaluator-side forecast instrument. Only the scores enter argmax.
fn forecast(j: &Job, w: &World, t: usize, r: &mut R, hist: &[(X, bool)], l: &mut Ledger) -> X {
    let kind = j.policy.strip_prefix("forecast-").unwrap();
    let pool: Vec<_> = (0..20).map(|_| r.row(j.n)).collect();
    let truth: Vec<_> = pool.iter().map(|x| w.event(x)).collect();
    let mut err = R(j.seed ^ ((t + 1) as u64 * 67823));
    let mut mask = [false; 20];
    let count = match kind {
        "cluster" => {
            if t % 8 < 2 {
                4
            } else {
                0
            }
        }
        "shift" => {
            if t >= 32 {
                2
            } else {
                0
            }
        }
        "horizon" => [0, 0, 1, 3][t / 16],
        "none" | "analytic" | "stump" | "simulation" => 0,
        _ => 1,
    };
    let index = match kind {
        "rare" => truth.iter().position(|b| *b).unwrap_or_else(|| err.n(20)),
        "edge" => pool
            .iter()
            .position(|x| x[3] == 9)
            .unwrap_or_else(|| err.n(20)),
        "shared" => 0,
        _ => err.n(20),
    };
    for k in 0..count {
        mask[(index + k) % 20] = true
    }
    let mut scores = vec![];
    for (i, x) in pool.iter().enumerate() {
        let score = match kind {
            "none" => 0.5,
            "analytic" => 0.0,
            "stump" => {
                let mut best = 0.0_f64;
                for a in 3..j.n {
                    let (mut n, mut y) = (2, 1);
                    for (z, b) in hist {
                        if z[a] == x[a] {
                            n += 1;
                            y += usize::from(*b)
                        }
                    }
                    best = best.max(y as f64 / n as f64)
                }
                best
            }
            _ => {
                let p = if kind == "over" { 1.0 } else { 0.95 };
                if truth[i] ^ mask[i] { p } else { 1.0 - p }
            }
        };
        scores.push(score);
        l.errors += usize::from((score > 0.5) != truth[i]);
        l.brier += (score - f64::from(truth[i])).powi(2);
    }
    l.proposals += 20;
    l.models += 20;
    l.forecasts += 20;
    let i = (0..20)
        .reduce(|a, b| if scores[b] > scores[a] { b } else { a })
        .unwrap();
    l.missed += usize::from(!truth[i] && truth.contains(&true));
    l.needless += usize::from(!truth[i]);
    pool[i].clone()
}
fn trial(j: &Job) -> ResultRow {
    assert!(
        (6..=32).contains(&j.n)
            && (j.p < 13 || j.n >= 7)
            && j.p <= 14
            && j.d < 4
            && j.rate > 0
            && j.rate <= 10000
            && j.budget <= 8192
            && (!j.policy.starts_with("forecast-") || j.budget == 64)
    );
    let start = Instant::now();
    let w = World::new(j);
    let mut draw = R(j.seed ^ 1347);
    let mut env = R(j.seed ^ 377);
    let mut noise = R(j.seed ^ 818);
    let mut val = R(j.seed ^ 121);
    let mut history: Vec<(X, bool)> = vec![];
    let mut seen = HashSet::new();
    let mut rules = if j.policy.starts_with("fork-") {
        (3..j.n).map(|i| Rule::All(vec![(i, 9)])).collect()
    } else {
        vec![]
    };
    let mut steps = vec![];
    let mut witnesses = vec![];
    let mut l = Ledger::default();
    let (mut encounter, mut recognized, mut expanded, mut internal, mut accurate) = (0, 0, 0, 0, 0);
    let mut fingerprint = 0u64;
    for t in 0..j.budget * 3 {
        if l.observed >= j.budget || l.units >= j.cap {
            break;
        }
        let (mut x, reason) = if j.policy.starts_with("forecast-") {
            (
                forecast(j, &w, t, &mut draw, &history, &mut l),
                j.policy.clone(),
            )
        } else if matches!(j.policy.as_str(), "passive" | "oracle") {
            l.proposals += 1;
            let hit = j.policy == "oracle" && t == 0 || draw.n(j.rate) == 0;
            (w.sample(&mut draw, j.n, hit), j.policy.clone())
        } else {
            select(
                j.policy.strip_prefix("fork-").unwrap_or(&j.policy),
                t,
                j.n,
                j.d,
                &mut draw,
                &history,
                &rules,
                &mut l,
            )
        };

        if j.p == 12 && j.policy == "passive" && draw.n(10) != 0 {
            x[0] = usize::from(w.event(&x))
        }
        if x.iter().any(|a| *a > 9) {
            l.invalid += 1;
            continue;
        }
        if j.p == 11 && x[0] == 0 {
            l.inaccessible += 1;
            continue;
        }
        if !seen.insert(x.clone()) {
            l.duplicate += 1
        }
        let cost = if j.p == 11 { 1 + x[0] } else { 1 };
        if l.units + cost > j.cap
            || (j.cap == 64 && (l.units + cost) * 100 + l.models + l.proposals > 6400)
        {
            break;
        }
        l.units += cost;
        l.mode[if recognized == 0 && rules.is_empty() {
            0
        } else if rules.len() > 1 {
            1
        } else {
            2
        }] += 1;
        l.models += 1;
        let before = predict(j.d, &x);
        let (mut y, mut hit) = w.read(&x, &mut env, j.heavy);
        if j.p == 7 && j.policy == "passive" && env.n(j.rate) == 0 {
            hit = true;
            y = match j.d {
                0 => y + 2 * x[0] as i64 + 3,
                1 => -1,
                2 => y + x[2] as i64 + 1,
                _ => -y - 1,
            }
        }
        let reported = match j.source.as_str() {
            "self" => before,
            "shared" => sensor(j.d, &x),
            "noisy" => {
                if noise.n(20) == 0 {
                    revised(j.d, &x, !hit)
                } else {
                    y
                }
            }
            "complement" => revised(j.d, &x, hit && x[1] != 0),
            "sensor" => y,
            _ => panic!("unknown source"),
        };
        for a in &x {
            fingerprint = fingerprint.wrapping_mul(31).wrapping_add(*a as u64)
        }
        l.observed += 1;
        internal += usize::from(reported == before);
        accurate += usize::from(y == before);
        if hit && encounter == 0 {
            encounter = l.observed
        }
        let discrepancy = reported != before;
        let old = rules.len();
        if discrepancy && recognized == 0 && !j.policy.starts_with("fork-") {
            recognized = l.observed;
            rules = expand(&x);
            expanded = rules.len();
            l.models += (j.n - 3)
                + 2 * (j.n - 5)
                + 2 * (j.n - 6)
                + 3 * (j.n - 3) * (j.n - 4) / 2
                + (j.n - 3) * (j.n - 4) * (j.n - 5) / 6;
            rules.retain(|h| {
                history.iter().all(|(z, b)| {
                    l.models += 1;
                    h.fires(z) == *b
                })
            });
        } else {
            if discrepancy && recognized == 0 {
                recognized = l.observed;
            }
            l.models += rules.len();
            rules.retain(|h| h.fires(&x) == discrepancy);
            if old == rules.len() {
                l.uninformative += 1
            }
        }
        if j.trace {
            steps.push(Step {
                x: x.clone(),
                reason,
                predicted: before,
                reported,
                independent: y,
                remaining: rules.len(),
                units: l.units,
            })
        }
        history.push((x, discrepancy));
        if !matches!(
            j.policy.as_str(),
            "passive" | "random" | "oracle" | "enumerate"
        ) && !j.policy.starts_with("forecast-")
            && rules.len() == 1
            && l.observed >= 8
        {
            break;
        }
    }
    // Freeze before scoring. No feedback, including failures, goes to selection.
    let rule = rules.first().cloned();
    let (mut validation, mut correct) = (0, 0);
    for i in 0..48 {
        let mut x = w.sample(&mut val, j.n, i % 2 == 0);
        if j.p == 11 && x[0] == 0 {
            x[0] = 1 + val.n(9)
        }
        let (y, _) = w.read(&x, &mut val, j.heavy);
        let predicted = revised(j.d, &x, rule.as_ref().is_some_and(|h| h.fires(&x)));
        l.models += 1;
        if i < 16 {
            l.checks += 1;
            validation += usize::from(y == predicted)
        } else {
            l.served += 1;
            correct += usize::from(y == predicted)
        }
        if j.trace {
            witnesses.push(Step {
                x,
                reason: if i < 16 { "validation" } else { "test" }.into(),
                predicted,
                reported: y,
                independent: y,
                remaining: rules.len(),
                units: l.units,
            })
        }
    }
    let recovered = !matches!(j.p, 0 | 7 | 8)
        && encounter > 0
        && rule.is_some()
        && validation == 16
        && correct == 32;
    let confidence = (internal + 1) as f64 / (l.observed + 2) as f64;
    std::hint::black_box((&history, &seen, &rules, &steps));
    l.ns = start.elapsed().as_nanos() as u64;
    ResultRow {
        ledger: l,
        encounter,
        recognized,
        expanded,
        rule,
        remaining: rules.len(),
        validation,
        correct,
        recovered,
        internal,
        accurate,
        confidence,
        steps,
        witnesses,
        fingerprint,
    }
}
fn main() {
    for line in io::stdin().lock().lines() {
        let jobs: Vec<Job> = serde_json::from_str(&line.unwrap()).unwrap();
        let rows: Vec<_> = jobs.iter().map(trial).collect();
        println!("{}", serde_json::to_string(&rows).unwrap());
    }
}
#[test]
fn independent_processes() {
    for d in 0..4 {
        for k in 0..1000 {
            let x = [k % 10, k / 10 % 10, k / 100];
            assert_eq!(sensor(d, &x), predict(d, &x))
        }
    }
}
#[test]
fn grammar_covers_sensor() {
    let mut r = R(12);
    for p in [1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 13, 14] {
        let j = Job {
            seed: 39,
            d: 2,
            p,
            n: 9,
            rate: 1000,
            policy: "oracle".into(),
            budget: 64,
            source: "sensor".into(),
            heavy: false,
            cap: 9999,
            trace: false,
        };
        let w = World::new(&j);
        let x = w.sample(&mut r, 9, true);
        let mut h = expand(&x);
        for i in 0..500 {
            let z = w.sample(&mut r, 9, i % 2 == 0);
            h.retain(|a| a.fires(&z) == w.event(&z))
        }
        assert!(!h.is_empty());
    }
}
