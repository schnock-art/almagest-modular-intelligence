//! Private CPU experiment. No external code or production registry mutation.
mod lifetime;
mod revision;
use ami::{
    registry::{Registry, Request},
    shortcut::{self, Op, Op::*},
};
use serde::Deserialize;
use serde_json::{Value, json};
use std::{
    io::{self, BufRead},
    time::Instant,
};

#[derive(Deserialize)]
struct Query {
    arm: String,
    kind: String,
    seed: usize,
    n: usize,
    cap: usize,
}
fn ns(t: Instant) -> u64 {
    t.elapsed().as_nanos() as u64
}
fn legacy(reg: &mut Registry, id: usize, path: &[Op], i: usize, x: u16) -> Option<u8> {
    let r = Request {
        i,
        id,
        path,
        revision: 1,
        workspace: true,
        shift: false,
        conditional: false,
        monitor: true,
        toll: 0,
        fault: false,
    };
    if !reg.contains(id) {
        reg.offer(r, 64, false);
    }
    reg.dispatch(r, x)
}

#[derive(Clone, Copy)]
struct Scope {
    evidence: bool,
    unique: bool,
    degrees: bool,
    represented: bool,
    grant: bool,
}
impl Scope {
    fn check(self) -> Result<(), &'static str> {
        if !self.grant {
            Err("authority")
        } else if !self.evidence {
            Err("evidence")
        } else if !self.unique {
            Err("ambiguous")
        } else if !self.degrees {
            Err("unit")
        } else if !self.represented {
            Err("representation")
        } else {
            Ok(())
        }
    }
}
#[derive(Clone)]
struct Capability {
    version: usize,
    path: Vec<Op>,
}
impl Capability {
    fn apply(&self, s: Scope, version: usize, x: u16) -> Option<u8> {
        s.check().ok()?;
        if self.version != version {
            return None;
        }
        shortcut::execute(&self.path, x)
    }
}
fn discover(arm: &str, samples: &[(u16, u8)], supplied: &[Op]) -> Option<Vec<Op>> {
    let fits = |p: &[Op]| {
        samples
            .iter()
            .all(|&(x, y)| shortcut::execute(p, x) == Some(y))
    };
    let primitives = [I, M, R, F, A(1), A(5), A(30)];
    if let Some(&op) = primitives.iter().find(|&&op| fits(&[op])) {
        return Some(vec![op]);
    }
    match arm {
        "fixed" => None,
        "legacy" | "authored" => Some(supplied.to_vec()),
        "simple" | "fresh" => {
            let k = samples[0].1;
            let a = A(((k as u16 + 1) % 181) as u8);
            Some(if arm == "fresh" {
                vec![U, D, M, a]
            } else {
                vec![M, a]
            })
        }
        "auto" => {
            // Search by increasing depth, including opposite orders.
            for k in 0..181 {
                for p in [[A(k), M], [M, A(k)], [A(k), I]] {
                    if fits(&p) {
                        return Some(p.to_vec());
                    }
                }
            }
            None
        }
        _ => panic!("unknown acquisition policy"),
    }
}
fn acquire(q: &Query) -> Value {
    let k = (1 + q.seed % 180) as u8;
    let s = Scope {
        grant: q.kind != "denied",
        evidence: q.kind != "absent",
        unique: q.kind != "ambiguous",
        degrees: q.kind != "unit",
        represented: q.kind != "lossy",
    };
    let spec =
        |x: u16| ((180 - x + k as u16 + u16::from(q.kind == "outside" && x == 179)) % 181) as u8;
    let samples = [0, 11, 87].map(|x| (x, spec(x)));
    let supplied = if q.arm == "legacy" {
        vec![U, D, F, M, A(k)]
    } else {
        vec![M, A(k)]
    };
    let start = Instant::now();
    let mut reg = Registry::default();
    let mut stages = [0; 3];
    let prepared = s.check().and_then(|()| {
        let t = Instant::now();
        let p = discover(&q.arm, &samples, &supplied);
        stages[0] = ns(t);
        let path = p.ok_or("missing")?;
        let t = Instant::now();
        let ok = (0..=180).all(|x| shortcut::execute(&path, x) == Some(spec(x)));
        stages[1] = ns(t);
        if !ok {
            return Err("counterexample");
        }
        let t = Instant::now();
        let cap = Capability {
            path,
            version: q.seed,
        };
        if q.arm == "legacy" {
            legacy(&mut reg, 0, &cap.path, 0, 0);
        }
        stages[2] = ns(t);
        Ok(cap)
    });
    let prep = ns(start);
    let mut fallback = 0;
    let answers: Vec<_> = (0..=181)
        .map(|x| {
            prepared.as_ref().ok().and_then(|c| {
                if q.arm == "legacy" {
                    legacy(&mut reg, 0, &c.path, x as usize + 1, x)
                } else {
                    if q.arm == "fresh" {
                        return discover("fresh", &samples, &[])
                            .and_then(|p| shortcut::execute(&p, x));
                    }
                    // A replacement must not inherit the old revision.
                    if x == 91 && q.arm == "auto" && c.apply(s, q.seed + 1, x).is_none() {
                        fallback += 1;
                        return discover("simple", &samples, &[])
                            .and_then(|p| shortcut::execute(&p, x));
                    }
                    c.apply(s, q.seed, x)
                }
            })
        })
        .collect();
    json!({"fallback":fallback,"wall":ns(start),"prep":prep,"stages":stages,"answers":answers,"reason":prepared.as_ref().err(),"path":prepared.ok().map(|c|c.path)})
}
fn run(q: &Query) -> Value {
    assert!(q.n <= 10000 && (1..=64).contains(&q.cap) && q.seed < 100000000);
    match q.kind.as_str() {
        "school" | "stable" | "cheap" | "mixed" | "shift" | "recurring" | "rare" | "frequent" => {
            lifetime::run(q)
        }
        "revision" => revision::run(q),
        "missing" | "unit" | "outside" | "absent" | "denied" | "ambiguous" | "lossy" => acquire(q),
        _ => panic!("unknown workload"),
    }
}
fn main() {
    for line in io::stdin().lock().lines() {
        println!("{}", run(&serde_json::from_str(&line.unwrap()).unwrap()));
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn scope() {
        let mut s = Scope {
            grant: true,
            evidence: true,
            unique: true,
            degrees: true,
            represented: true,
        };
        let c = Capability {
            version: 2,
            path: vec![M, A(3)],
        };
        assert_eq!(c.apply(s, 2, 1), Some(1));
        assert_eq!(c.apply(s, 1, 1), None);
        s.grant = false;
        assert_eq!(c.apply(s, 2, 1), None);
    }
}
