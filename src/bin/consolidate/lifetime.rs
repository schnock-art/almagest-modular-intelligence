use super::{
    tree::{Bill, Book, NOVEL, word},
    world::draw,
};
use ami::{
    registry::State,
    shortcut::{Op::*, *},
};
use serde::Serialize;
use serde_json::{Value, json};
use std::time::Instant;

struct Demand {
    p: Path,
    x: u16,
    k: u8,
    capacity: usize,
    tap: bool,
}
fn generate(seed: u64, i: usize) -> Demand {
    let phase = i / 128;
    let pool: &[&str] = match phase {
        1 => &["abc", "bab", "bc", "ca"],
        2 | 16 => &NOVEL,
        3 => &["ab", "abc"],
        5 => &["abc", "bab"],
        _ => &["ab", "ac"],
    };
    let k = if (384..1024).contains(&i) { 8 } else { 7 };
    Demand {
        p: word(pool[draw(seed, i, 1) % pool.len()], k),
        x: (draw(seed, i, 0) % 181) as u16,
        k,
        capacity: if phase == 5 { 2 } else { 8 },
        tap: phase == 6,
    }
}
struct Backend(bool, u64);
impl Backend {
    fn serve(&self, v: u8) -> u8 {
        (v + u8::from(self.0)) % 181
    }
}
#[derive(Default, Serialize)]
struct Repair {
    correction: u16,
    shadow: u8,
    active: bool,
    log: Vec<(usize, State)>,
}
impl Repair {
    fn dispatch(
        &mut self,
        i: usize,
        v: u8,
        x: u16,
        p: &[Op],
        backend: &Backend,
        bill: &mut Bill,
    ) -> u8 {
        let live = backend.serve(v);
        let edit = |z: u8, delta: u16| ((u16::from(z) + delta) % 181) as u8;
        let served = if self.active {
            bill.repair += 1;
            edit(live, self.correction)
        } else {
            live
        };
        let mut paired = |z: u16| {
            bill.feedback += 1;
            bill.monitor += ticks(p) as u64;
            execute(p, z).unwrap()
        };
        if self.shadow > 0 {
            let trusted = paired(x);
            bill.repair += 1;
            if edit(live, self.correction) != trusted {
                self.shadow = 0;
                self.log.push((i, State::Rejected))
            } else {
                self.shadow -= 1;
                if self.shadow == 0 {
                    self.active = true;
                    self.log.push((i, State::Active))
                }
            }
        } else if i.is_multiple_of(8) {
            let trusted = paired(x);
            if served != trusted {
                if self.active {
                    self.active = false;
                    self.log.push((i, State::Suspended));
                    self.log.push((i, State::Retired));
                } else {
                    self.correction = (181 + u16::from(trusted) - u16::from(live)) % 181;
                    self.log.push((i, State::Proposed));
                    let probe = |j: usize| (draw(backend.1, 10000 + i, j) % 181) as u8;
                    let mut ok = true;
                    for j in 1..=3 {
                        let z = probe(j);
                        let witness = paired(z.into());
                        // Both the trusted execution and the tested backend are charged.
                        let raw = backend.serve(execute(p, z.into()).unwrap());
                        ok &= edit(raw, self.correction) == witness;
                    }
                    bill.repair += 3 * (ticks(p) as u64 + 1);
                    if ok {
                        self.shadow = 2;
                        self.log.push((i, State::Validated));
                        self.log.push((i, State::Shadow))
                    }
                }
            }
        }
        served
    }
}
#[derive(Default)]
struct Agent {
    book: Book,
    bill: Bill,
    history: Vec<Path>,
    repair: Repair,
    version: u8,
    errors: usize,
    reuse: usize,
    peak: usize,
}
impl Agent {
    fn request(
        &mut self,
        i: usize,
        demand: &Demand,
        mode: &str,
        backend: &Backend,
    ) -> Option<(u8, Option<u8>)> {
        let Demand {
            ref p,
            x,
            k,
            capacity,
            tap,
        } = *demand;
        let mined = matches!(mode, "complete" | "plain" | "no_repair" | "forget");
        if self.version != k {
            let old = self.version;
            self.version = k;
            let before = self.book.entries.len();
            self.book.entries.retain(|d| !d.original.contains(&A(old)));
            self.bill.retire += (before - self.book.entries.len()) as u64;
            self.history.retain(|h| !h.contains(&A(old)));
            if mode == "manual" {
                self.book = Book::manual(k, &mut self.bill)
            }
        }
        if self.book.entries.len() > capacity {
            self.bill.retire += (self.book.entries.len() - capacity) as u64;
            self.book.entries.truncate(capacity);
        }
        if i.is_multiple_of(32) {
            if mined && i > 0 {
                if mode == "forget" {
                    self.bill.retire += self.book.entries.len() as u64;
                    self.book = Book::default()
                }
                self.book.mine(
                    &self.history,
                    capacity,
                    mode != "plain",
                    true,
                    &mut self.bill,
                );
                self.history.clear();
            }
            self.bill.rent += self.book.entries.len() as u64;
        }
        if mined {
            self.bill.trace += p.len() as u64;
            self.history.push(p.to_vec())
        }
        if mode == "compiler" && !self.book.entries.iter().any(|entry| entry.original == *p) {
            if self.book.entries.len() == capacity {
                self.book.entries.remove(0);
                self.bill.retire += 1;
            }
            self.book
                .add(p.to_vec(), vec![], true, None, &mut self.bill);
        }
        self.peak = self.peak.max(self.book.entries.len());
        let mut run = |q: &[Op], v: u16| {
            let ids = self.book.plan(q, &mut self.bill);
            self.reuse += ids.iter().filter(|&&id| id != usize::MAX).count();
            self.book.execute(q, &ids, v, &mut self.bill)
        };
        let (v, mid) = if tap {
            let z = run(&p[..2], x)?;
            (run(&p[2..], z.into())?, Some(z))
        } else {
            (run(p, x)?, None)
        };
        let served = if mode == "no_repair" {
            backend.serve(v)
        } else {
            self.repair.dispatch(i, v, x, p, backend, &mut self.bill)
        };
        Some((served, mid))
    }
}
fn trajectory(seed: u64, mode: &str) -> Value {
    let mut a = Agent::default();
    let mut phases = vec![];
    let mut cost = 0;
    let mut errors = 0;
    let mut reused = 0;
    let mut ns = 0u64;
    for i in 0..1024 {
        let d = generate(seed, i);
        let backend = Backend((512..640).contains(&i), seed);
        let now = Instant::now();
        let result = if a.bill.total() >= 200000 {
            None
        } else {
            a.request(i, &d, mode, &backend)
        };
        ns += now.elapsed().as_nanos() as u64;
        let reference = execute(&d.p, d.x).unwrap();
        let tap = d.tap.then(|| execute(&d.p[..2], d.x).unwrap());
        a.errors += usize::from(result != Some((reference, tap)) || a.bill.total() > 200000);
        if i % 128 == 127 {
            phases.push(json!({"ticks":a.bill.total()-cost,"errors":a.errors-errors,"reuse":a.reuse-reused,"definitions":a.book.entries.len()}));
            errors = a.errors;
            cost = a.bill.total();
            reused = a.reuse;
        }
    }
    json!({"bill":a.bill,"cost":cost,"errors":errors,"loss":cost+200*errors as u64,"phases":phases,"repair":a.repair,
 "reuse":a.reuse,"peak":a.peak,"ns":ns})
}
fn order(seed: u64, reverse: bool) -> Value {
    let mut a = Agent::default();
    for i in 0..384 {
        let d = generate(
            seed,
            if reverse {
                (2 - i / 128) * 128 + i % 128
            } else {
                i
            },
        );
        let y = a.request(i, &d, "complete", &Backend(false, seed)).unwrap();
        assert_eq!(Some(y.0), execute(&d.p, d.x))
    }
    let training = a.bill.total();
    let mut usage = vec![0; a.book.entries.len()];
    let mut errors = 0;
    for i in 2048..2176 {
        let d = generate(seed, i);
        let plan = a.book.plan(&d.p, &mut a.bill);
        for &id in &plan {
            if id != usize::MAX {
                usage[id] += 1
            }
        }
        errors += usize::from(a.book.execute(&d.p, &plan, d.x, &mut a.bill) != execute(&d.p, d.x));
    }
    assert!(a.bill.total() <= 200000);
    json!({"definitions":a.book,"usage":usage,"training":training,"test":a.bill.total()-training,"errors":errors})
}
pub fn run(seed: u64) -> Value {
    let mut rows = json!({});
    for m in [
        "flat",
        "manual",
        "compiler",
        "complete",
        "plain",
        "no_repair",
        "forget",
        "no_discovery",
    ] {
        rows[m] = trajectory(seed, m)
    }
    let forward = order(seed, false);
    assert_eq!(forward, order(seed, false));
    rows["order"] = json!({"forward":forward,"reverse":order(seed,true)});
    rows
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn wrap_and_retire() {
        for x in 0..=180 {
            let p = [I];
            let mut r = Repair::default();
            let mut bill = Bill::default();
            for i in 0..3 {
                r.dispatch(i, x, x.into(), &p, &Backend(true, 84), &mut bill);
            }
            assert!(r.active);
            assert_eq!(
                r.dispatch(3, x, x.into(), &p, &Backend(true, 84), &mut bill),
                x
            );
            r.dispatch(8, x, x.into(), &p, &Backend(false, 84), &mut bill);
            assert!(!r.active);
        }
    }
    #[test]
    fn whole_lifetime() {
        let row = trajectory(47, "complete");
        assert_eq!(row["errors"], 4);
        assert_eq!(row["phases"][5]["definitions"], 2);
        assert_eq!(row["repair"]["active"], false)
    }
}
