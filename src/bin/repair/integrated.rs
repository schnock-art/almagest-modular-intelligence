use crate::{detect::Monitor, locate::Probe, world::draw};
use ami::registry::State;
use serde::Serialize;
use serde_json::{Value, json};

#[derive(Clone, Copy, Debug, Serialize, PartialEq)]
enum Edit {
    Offset(usize, i32),
    Gain(usize),
    Local(usize),
    Rollback,
}
impl Edit {
    fn price(self) -> usize {
        match self {
            Self::Offset(..) => 4,
            Self::Gain(_) => 5,
            _ => 8,
        }
    }
}
struct Response {
    // Coordinates relative to input, exposed only where taps are available.
    taps: [Option<i32>; 4],
    value: Option<i32>,
    expected: Option<i32>,
    protected: i32,
    redundant: i32,
    raw: i32,
}
impl Response {
    fn ok(&self) -> bool {
        self.expected.is_some() && self.value == self.expected && self.protected == self.raw
    }
}
trait Interface {
    fn steps(&self) -> [i32; 4];
    fn query(&self, index: usize, edit: Option<Edit>) -> Response;
}
#[derive(Default, Serialize)]
struct Outcome {
    confirmed: bool,
    suspicious: bool,
    labels: usize,
    probes: usize,
    location: Option<usize>,
    choice: Option<Edit>,
    validated: usize,
    shadow: usize,
    monitored: usize,
    adopted: bool,
    retired: bool,
    cost: usize,
    log: Vec<(State, &'static str)>,
}
impl Outcome {
    fn live(&self) -> Option<Edit> {
        self.choice.filter(|_| self.adopted && !self.retired)
    }
    fn reject(&mut self, why: &'static str) {
        self.log.push((State::Rejected, why))
    }
}
fn diagnose(api: &impl Interface, result: &mut Outcome) -> Vec<Edit> {
    let steps = api.steps();
    let mut possible = [false; 4];
    let mut probes = vec![];
    for i in 16..25 {
        let obs = api.query(i, None);
        result.probes += 1;
        result.cost += 1;
        let p = Probe {
            steps: &steps,
            observed: &obs.taps,
        };
        let mut previous = 0;
        for (j, flag) in possible.iter_mut().enumerate() {
            let Some(current) = p.residual(j) else {
                return vec![];
            };
            *flag |= previous != current;
            previous = current;
        }
        probes.push(obs);
    }
    if possible.iter().filter(|b| **b).count() != 1 {
        return vec![];
    }
    let j = possible.iter().position(|b| *b).unwrap();
    result.location = Some(j);
    let local = |o: &Response| {
        let prior = if j == 0 { 0 } else { o.taps[j - 1].unwrap() };
        (o.raw + prior + steps[j], o.raw + o.taps[j].unwrap())
    };
    let (want, got) = local(&probes[0]);
    [Edit::Offset(j, got - want), Edit::Gain(j), Edit::Local(j)]
        .into_iter()
        .filter(|&edit| {
            probes.iter().all(|o| {
                let (want, got) = local(o);
                let repaired = match edit {
                    Edit::Offset(_, v) => got - v,
                    Edit::Gain(_) => got / 2,
                    _ => want,
                };
                repaired == want
                    && o.expected
                        .is_some_and(|target| o.value == Some(target + got - repaired))
                    && o.protected == o.raw
            })
        })
        .collect()
}
fn policy(api: &impl Interface, conventional: bool) -> Outcome {
    let mut monitor = Monitor::default();
    let mut result = Outcome::default();
    for i in 0..8 {
        let r = api.query(i, None);
        result.labels += usize::from(r.expected.is_some());
        monitor.observe(
            r.raw,
            r.value.is_some(),
            r.value != Some(r.redundant),
            r.expected.map(|_| r.ok()),
        );
    }
    result.suspicious = monitor.disagreement || monitor.drift;
    result.confirmed = monitor.confirmed();
    if !result.confirmed || result.labels < 2 {
        result.reject("insufficient confirmation");
        return result;
    }
    result.log.push((State::Proposed, "confirmed"));
    let menu = if conventional {
        vec![Edit::Rollback]
    } else {
        diagnose(api, &mut result)
    };
    result.choice = menu.into_iter().min_by_key(|e| e.price());
    let Some(edit) = result.choice else {
        result.reject("unresolved origin");
        return result;
    };
    result.cost += edit.price();
    result.log.push((State::Evaluating, "isolated tests"));
    for i in 32..40 {
        result.cost += 1;
        result.validated += 1;
        if !api.query(i, Some(edit)).ok() {
            result.reject("validation");
            return result;
        }
    }
    result.log.push((State::Validated, "held-out probes"));
    result.log.push((State::Shadow, "original remains live"));
    for i in 48..50 {
        result.shadow += 1;
        result.cost += 1;
        let served = api.query(i, None);
        let trial = api.query(i, Some(edit));
        if !trial.ok() || trial.protected != served.protected {
            result.reject("shadow");
            return result;
        }
    }
    result.adopted = true;
    result.log.push((State::Active, "two paired successes"));
    for i in 64..72 {
        result.monitored += 1;
        result.cost += 1;
        if !api.query(i, result.live()).ok() {
            result.log.push((State::Suspended, "new residual"));
            result.retired = true;
            result.log.push((State::Retired, "restore base"));
            break;
        }
    }
    result
}

// Only the evaluator has access to injection and final audit.
struct Fixture<'a> {
    seed: u64,
    g: usize,
    regime: &'a str,
    site: usize,
}
impl Interface for Fixture<'_> {
    fn steps(&self) -> [i32; 4] {
        std::array::from_fn(|j| 1 + (draw(self.seed, self.g, j) % 5) as i32)
    }
    fn query(&self, i: usize, edit: Option<Edit>) -> Response {
        let raw = (draw(self.seed, self.g * 256 + i, 8) % 25) as i32 - 12;
        let steps = self.steps();
        let expected = raw + steps.iter().sum::<i32>();
        let mut z = raw;
        let mut taps = [None; 4];
        for (j, v) in steps.into_iter().enumerate() {
            let clean = z + v;
            z = clean;
            if edit != Some(Edit::Rollback) {
                if j == self.site {
                    match self.regime {
                        "healthy" | "misleading" | "loss" => (),
                        "scale" => z *= 2,
                        _ => z += 3,
                    }
                }
                if self.regime == "double" && j == (self.site + 1) % 4 {
                    z += 3
                }
                match edit {
                    Some(Edit::Offset(k, d)) if k == j => z -= d,
                    Some(Edit::Gain(k)) if k == j => z /= 2,
                    Some(Edit::Local(k)) if k == j => z = clean,
                    _ => (),
                }
            }
            if !(self.regime == "hidden" && j == 0 || self.regime == "loss") {
                taps[j] = Some(z - raw)
            }
        }
        if self.regime == "regress" && i >= 68 {
            z += 3
        }
        Response {
            raw,
            expected: (self.regime != "sparse" || i == 7 || i >= 8).then_some(expected),
            protected: raw,
            taps,
            value: (self.regime != "loss").then_some(z),
            redundant: expected + 3 * i32::from(self.regime == "misleading"),
        }
    }
}
fn audit(f: &Fixture, edit: Option<Edit>) -> usize {
    (80..112).filter(|&i| f.query(i, edit).ok()).count()
}
fn oracle(f: &Fixture) -> (usize, usize) {
    let mut options = vec![None, Some(Edit::Rollback)];
    for j in 0..4 {
        for d in -64..=64 {
            options.push(Some(Edit::Offset(j, d)))
        }
        options.extend([Some(Edit::Gain(j)), Some(Edit::Local(j))]);
    }
    options
        .into_iter()
        .filter(|&e| e.is_none() || (32..40).all(|i| f.query(i, e).ok()))
        .map(|e| (audit(f, e), e.map_or(0, Edit::price)))
        .max_by_key(|&(correct, cost)| (correct, std::cmp::Reverse(cost)))
        .unwrap()
}
pub fn run(seed: u64) -> Value {
    let mut rows = json!({});
    for env in [
        "healthy",
        "misleading",
        "single",
        "scale",
        "sparse",
        "hidden",
        "loss",
        "double",
        "regress",
    ] {
        let mut episodes = vec![];
        for g in 0..24 {
            let site = draw(seed, g, 9) % if env == "hidden" { 2 } else { 4 };
            let f = Fixture {
                seed,
                g,
                regime: env,
                site,
            };
            let a = policy(&f, false);
            let c = policy(&f, true);
            episodes.push(json!({"target":a,"conventional":c,"correct":[audit(&f,None),audit(&f,a.live()),audit(&f,c.live())],
 "oracle":oracle(&f),"localized":a.location==Some(site),"protected_changes":(80..112).filter(|&i|f.query(i,a.live()).protected!=f.query(i,None).protected).count()}));
        }
        rows[env] = json!(episodes)
    }
    rows
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn withheld_and_ambiguous() {
        let mut f = Fixture {
            seed: 97,
            g: 1,
            regime: "sparse",
            site: 0,
        };
        for i in 0..7 {
            assert!(f.query(i, None).expected.is_none())
        }
        let o = policy(&f, false);
        assert!(o.confirmed);
        assert_eq!(o.labels, 1);
        assert_eq!(o.probes, 0);
        assert!(o.live().is_none());
        f.regime = "hidden";
        for j in [0, 1] {
            f.site = j;
            let x = policy(&f, false);
            assert!(x.location.is_none());
            assert!(!x.adopted);
        }
    }
    #[test]
    fn reject_disagreement_and_rollback() {
        let mut f = Fixture {
            seed: 91,
            g: 0,
            regime: "misleading",
            site: 2,
        };
        let o = policy(&f, false);
        assert!(o.suspicious && !o.confirmed && !o.adopted);
        f.regime = "regress";
        let original = f.query(80, None).value;
        let r = policy(&f, false);
        assert_eq!(r.location, Some(2));
        assert_eq!((r.validated, r.shadow, r.monitored), (8, 2, 5));
        assert!(r.adopted && r.retired);
        assert_eq!(f.query(80, r.live()).value, original);
        assert_eq!(r.log.last().unwrap().0, State::Retired);
    }
    #[test]
    fn single_fault_repair_preserves_outputs() {
        for site in 0..4 {
            for regime in ["scale", "single"] {
                let f = Fixture {
                    seed: 99,
                    g: 1,
                    regime,
                    site,
                };
                let r = policy(&f, false);
                assert_eq!(r.location, Some(site));
                assert!(r.live().is_some());
                assert_eq!(audit(&f, r.live()), 32);
            }
        }
    }
}
