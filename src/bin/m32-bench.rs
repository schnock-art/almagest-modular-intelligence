use ami::{Representation, m32::*};
use serde::Serialize;
use std::{hint::black_box, time::Instant};

const POLICIES: [Policy; 4] = [
    Policy::First,
    Policy::Cheapest,
    Policy::Fixed,
    Policy::Aware,
];
#[derive(Clone, Copy)]
struct Model {
    u: u8,
    ticks: u32,
}
fn catalog(n: usize, d: u8, simple: bool) -> (Vec<Capability>, Vec<Model>) {
    (0..n)
        .map(|i| {
            let k = if simple { 2 } else { i % 8 };
            let u = [30, 45, 0, 0, 0, 5, 12, 20][k];
            let ticks = if simple {
                2
            } else {
                [3, 1, 9, 2, 1, 4, 6, 2][k]
            };
            let exact = Branch {
                domain: Some(Domain::A),
                output: Output::Identity,
                floor: Evidence::Guaranteed(0),
                error: Some(0),
                ticks: Some(8),
                revision: 1,
                source: 100,
            };
            let primary = Branch {
                domain: (k == 3).then_some(Domain::B),
                output: match k {
                    5 => Output::RoundFive,
                    7 => Output::Constant(90),
                    _ => Output::Identity,
                },
                floor: match k {
                    1 => Evidence::Empirical(u),
                    5 => Evidence::Conditional(Domain::A, u),
                    6 => Evidence::Unknown,
                    _ => Evidence::Guaranteed(u),
                },
                error: match k {
                    1 | 6 => None,
                    5 => Some(4),
                    7 => Some(90),
                    _ => Some(0),
                },
                ticks: (k != 6).then_some(ticks),
                revision: 1,
                source: k as u32,
            };
            (
                Capability {
                    representation: Representation::AngularDistanceDegreesV1,
                    degrees: k != 4,
                    ecliptic: true,
                    depth: d,
                    primary,
                    fallback: (k == 0).then_some(exact),
                },
                Model {
                    u,
                    ticks: ticks.into(),
                },
            )
        })
        .unzip()
}
fn tasks() -> Vec<Task> {
    let mut tasks = vec![];
    for threshold in [1, 10, 45, 90, 170, 180] {
        for request in [Request::Below, Request::AtOrAbove, Request::Both] {
            for p in 0..8 {
                tasks.push(Task {
                    threshold,
                    request,
                    domain: match p {
                        1 => Domain::B,
                        6 => Domain::C,
                        _ => Domain::A,
                    },
                    mandatory: p == 5,
                    fallback: p == 3,
                    budget: match p {
                        2 => Some(5),
                        3 => Some(20),
                        7 => Some(1),
                        _ => None,
                    },
                    max_error: match p {
                        4 => Some(0),
                        5 => Some(4),
                        _ => None,
                    },
                });
            }
        }
    }
    tasks
}
fn inputs() -> Vec<u8> {
    [32u32, 320, 3200]
        .into_iter()
        .flat_map(|mut x| {
            (0..64).map(move |_| {
                x = x.wrapping_mul(1664525).wrapping_add(1013904223);
                (x % 181) as u8
            })
        })
        .collect()
}
#[derive(Default, Clone, Copy, Debug, PartialEq, Eq)]
struct Outcome {
    class: u8,
    ticks: u32,
    fb: bool,
}
fn classify(x: u8, u: u8, h: u8) -> u8 {
    if x < h && h - x > u {
        1
    } else if x >= h && x - h >= u {
        2
    } else {
        0
    }
}
fn dispatch(p: &Plan, cs: &[Capability], models: &[Model], mut x: u8) -> Outcome {
    assert!(p.current(p.task, cs));
    let Some(i) = p.selected else {
        return Outcome::default();
    };
    let c = cs[i];
    if c.eligible(p.task).is_err() {
        return Outcome::default();
    }
    for _ in 0..c.depth {
        x = black_box(x)
    }
    let y = match c.primary.output {
        Output::Identity => x,
        Output::RoundFive => x / 5 * 5,
        Output::Constant(v) => v,
    };
    let class = classify(y, models[i].u, p.task.threshold);
    let fb = class == 0 && p.candidates[i].use_fallback;
    Outcome {
        class: if fb {
            classify(x, 0, p.task.threshold)
        } else {
            class
        },
        ticks: models[i].ticks + u32::from(c.depth) + if fb { 8 } else { 0 },
        fb,
    }
}

// Offline only. Enumerate the finite receiver using signed intervals.
// Independent hard checks and execution for the frozen catalog.
struct Reference {
    eligible: bool,
    useful: bool,
    outcomes: Vec<Outcome>,
}
fn oracle(t: Task, c: Capability, m: Model) -> Reference {
    let limit = t.budget.map(u32::from).unwrap_or(u32::MAX);
    let cost = m.ticks + c.depth as u32;
    let fb = t.fallback && c.fallback.is_some() && cost + 8 <= limit;
    let valid = |b: Branch| {
        (b.domain.is_none() || b.domain == Some(t.domain))
            && match t.max_error {
                None => true,
                Some(v) => matches!(b.error,Some(e) if e<=v),
            }
    };
    let eligible = c.degrees
        && c.ecliptic
        && c.representation == Representation::AngularDistanceDegreesV1
        && valid(c.primary)
        && (!fb || valid(c.fallback.unwrap()))
        && cost <= limit
        && (t.budget.is_none() || c.primary.ticks.is_some());
    let mut seen = [false; 3];
    let outcomes = (0..=180i32)
        .map(|x| {
            if !eligible {
                return Outcome::default();
            }
            let y = match c.primary.output {
                Output::Constant(v) => v.into(),
                Output::RoundFive => x - x % 5,
                _ => x,
            };
            let h = i32::from(t.threshold);
            let u = i32::from(m.u);
            let mut class = if y + u < h {
                1
            } else if y - u >= h {
                2
            } else {
                0
            };
            let used = class == 0 && fb;
            if used {
                class = if x < h { 1 } else { 2 }
            }
            seen[class as usize] = true;

            Outcome {
                class,
                fb: used,
                ticks: cost + 8 * u32::from(used),
            }
        })
        .collect();
    let useful = eligible
        && (!t.mandatory || !seen[0])
        && match t.request {
            Request::Both => seen[1] && seen[2],
            Request::Below => seen[1],
            Request::AtOrAbove => seen[2],
        };
    Reference {
        eligible,
        useful,
        outcomes,
    }
}
#[derive(Default, Serialize)]
struct Score {
    candidates: usize,
    infeasible: usize,
    rejected_useful: usize,
    retained_bad: usize,
    unsound: usize,
    selections_bad: usize,
    blocked: usize,
    abstain: usize,
    correct: usize,
    wrong: usize,
    fallback: usize,
    ticks: i64,
    bytes: usize,
    coverage: f64,
    avoided: i64,
    ticks_per_correct: Option<f64>,
    ns_per_correct: Option<f64>,
}
impl Score {
    fn add(&mut self, o: Outcome, x: u8, t: Task) {
        self.ticks += i64::from(o.ticks);
        self.fallback += usize::from(o.fb);
        if o.class == 0 {
            self.abstain += 1
        } else if (o.class == 1) == (x < t.threshold) {
            self.correct += 1
        } else {
            self.wrong += 1
        }
    }
}
fn score(ts: &[Task], xs: &[u8], cs: &[Capability], ms: &[Model]) -> [Score; 5] {
    let mut scores: [Score; 5] = Default::default();
    for &t in ts {
        let refs: Vec<_> = cs.iter().zip(ms).map(|(&c, &m)| oracle(t, c, m)).collect();
        for &x in xs {
            let best = refs
                .iter()
                .filter(|r| r.useful)
                .map(|r| r.outcomes[x as usize])
                .filter(|o| o.class != 0 && (o.class == 1) == (x < t.threshold))
                .min_by_key(|o| o.ticks)
                .unwrap_or_default();
            scores[4].add(best, x, t);
        }
        for (s, policy) in scores.iter_mut().zip(POLICIES) {
            let p = plan(t, cs, policy);
            s.bytes = s.bytes.max(p.bytes());
            for (candidate, r) in p.candidates.iter().zip(&refs) {
                s.candidates += 1;
                s.infeasible += usize::from(!r.useful);
                s.rejected_useful += usize::from(r.useful && candidate.rejected.is_some());
                s.retained_bad += usize::from(!r.useful && candidate.rejected.is_none());
                if matches!(
                    candidate.rejected,
                    Some(Reason::Mandatory | Reason::MissingClass)
                ) {
                    assert!(r.eligible);
                    let mask = r.outcomes.iter().fold(0, |a, o| a | o.class);
                    s.unsound += usize::from(match candidate.rejected {
                        Some(Reason::Mandatory) => r.outcomes.iter().all(|o| o.class != 0),
                        _ => mask & t.request as u8 == t.request as u8,
                    });
                }
            }
            for &x in xs {
                let o = dispatch(&p, cs, ms, x);
                if let Some(i) = p.selected {
                    let r = &refs[i];
                    s.selections_bad += usize::from(!r.useful);
                    s.blocked += usize::from(!r.eligible);
                    assert_eq!(o, r.outcomes[x as usize]);
                }
                s.add(o, x, t)
            }
        }
    }
    scores
}
fn sweep() {
    let (cs, _) = catalog(8, 1, false);
    let mut c = cs[2];
    let mut t = tasks()[0];
    for threshold in 0..=180 {
        t.threshold = threshold;
        for u in 0..=180 {
            c.primary.floor = Evidence::Guaranteed(u);
            let r = oracle(t, c, Model { u, ticks: 9 });
            for request in [Request::Below, Request::AtOrAbove, Request::Both] {
                t.request = request;
                let mask = r.outcomes.iter().fold(0, |a, o| a | o.class);
                assert_eq!(c.feasible(t).is_ok(), mask & request as u8 == request as u8);
            }
        }
    }
}
fn median(xs: &[f64]) -> f64 {
    let mut v = xs.to_vec();
    v.sort_by(f64::total_cmp);
    v[v.len() / 2]
}
fn main() {
    let args: Vec<_> = std::env::args().collect();
    if args[1] == "sweep" {
        sweep();
        println!("true");
        return;
    }
    let n = args[1].parse().unwrap();
    let d = args[2].parse().unwrap();
    let simple = args[3] == "simple";
    assert!(
        matches!(n, 8 | 32) && matches!(d, 1 | 4) && matches!(args[3].as_str(), "simple" | "mixed")
    );
    let ts = tasks();
    let xs = inputs();
    let (cs, ms) = catalog(n, d, simple);
    let mut scores = score(&ts, &xs, &cs, &ms);
    let count = (ts.len() * xs.len()) as f64;
    let mut build = vec![];
    let mut planning: [Vec<f64>; 4] = Default::default();
    let mut joint = planning.clone();
    for pass in 0..8 {
        let now = Instant::now();
        for _ in 0..ts.len() * xs.len() {
            black_box(catalog(black_box(n), d, simple));
        }
        if pass > 0 {
            build.push(now.elapsed().as_nanos() as f64 / count)
        }
        for j in 0..4 {
            let i = (j + pass) % 4;
            let policy = POLICIES[i];
            let now = Instant::now();
            for &t in &ts {
                for _ in &xs {
                    black_box(plan(black_box(t), &cs, policy));
                }
            }
            if pass > 0 {
                planning[i].push(now.elapsed().as_nanos() as f64 / count)
            }
            let now = Instant::now();
            for &t in &ts {
                for &x in &xs {
                    let (routes, models) = catalog(black_box(n), d, simple);
                    let p = plan(t, &routes, policy);
                    black_box(dispatch(&p, &routes, &models, x));
                }
            }
            if pass > 0 {
                joint[i].push(now.elapsed().as_nanos() as f64 / count)
            }
        }
    }
    let first = scores[0].ticks;
    let times = joint.each_ref().map(|v| median(v));
    for (i, s) in scores.iter_mut().enumerate() {
        s.coverage = 1. - s.abstain as f64 / count;
        s.avoided = first - s.ticks;
        assert_eq!(s.unsound + s.rejected_useful, 0);
        if s.correct > 0 {
            s.ticks_per_correct = Some(s.ticks as f64 / s.correct as f64);
            s.ns_per_correct = times.get(i).map(|v| v * count / s.correct as f64);
        }
    }
    let useful = (0..3).all(|i| {
        scores[3].correct >= scores[i].correct
            && scores[3].wrong <= scores[i].wrong
            && times[3] <= 0.9 * times[i]
    });
    println!(
        "{}",
        serde_json::json!({"n":n,"depth":d,"simple":simple,"scores":scores,"useful":useful,
 "build":median(&build),"plan":planning.each_ref().map(|v|median(v)),"joint":times,
 "raw":[build],"raw_plan":planning,"raw_joint":joint})
    );
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn exhaustive() {
        sweep()
    }
    #[test]
    fn revisions_and_evidence() {
        let (mut cs, _) = catalog(8, 1, false);
        let mut t = tasks()[3];
        let p = plan(t, &cs, Policy::Aware);
        assert!(p.current(t, &cs));
        let mut unrelated = cs.clone();
        unrelated[0].primary.revision += 1;
        assert!(p.current(t, &cs));
        assert!(!p.current(t, &unrelated));
        cs[0].fallback.as_mut().unwrap().revision += 1;
        assert!(!p.current(t, &cs));
        cs[1].primary.ticks = Some(10);
        assert!(!p.current(t, &cs));
        assert!(cs[1].feasible(t).is_ok());
        assert_eq!(cs[6].feasible(t), Err(Reason::UnknownCost));
        assert!(cs[0].feasible(t).is_ok());
        t.budget = Some(11);
        assert_eq!(cs[0].feasible(t), Err(Reason::MissingClass));
        assert_eq!(cs[5].feasible(t), Err(Reason::MissingClass));
        t.domain = Domain::B;
        assert!(cs[5].feasible(t).is_ok());
    }
    #[test]
    fn agreement() {
        for simple in [false, true] {
            for depth in [1, 4] {
                let (cs, ms) = catalog(8, depth, simple);
                let results = score(&tasks(), &(0..=180).collect::<Vec<_>>(), &cs, &ms);
                assert_eq!(
                    results[3].rejected_useful + results[3].unsound + results[3].blocked,
                    0
                );
            }
        }
    }
}
