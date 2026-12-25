//! The environment supplies observations only at introduction or authorised recovery.
//! Operational routing sees keys, availability and a packet budget, never truth or seeds.
use super::*;
#[derive(Clone)]
struct Entry {
    key: usize,
    line: Line,
    examples: Points,
    primary: bool,
}
#[derive(Default)]
struct Site(Vec<Entry>);
impl Site {
    fn lookup(&self, k: usize) -> Option<&Entry> {
        self.0.iter().find(|e| e.key == k)
    }
    fn put(&mut self, e: Entry, b: &mut Bill) {
        if self.lookup(e.key).is_some() {
            return;
        }
        if self.0.len() == 6 {
            self.0.remove(0);
            b.maintenance += 1;
        }
        self.0.push(e);
        b.maintenance += 1;
    }
}
#[derive(Default)]
struct Fleet {
    sites: [Site; 3],
    archive: Vec<Entry>,
    rebuilt: usize,
    remote: usize,
    copies: usize,
}
struct Channel {
    open: bool,
    price: usize,
    remaining: usize,
}
impl Channel {
    fn transmit(&mut self, n: usize, b: &mut Bill) -> bool {
        if !self.open || self.remaining < n {
            return false;
        }
        self.remaining -= n;
        b.send(n, self.price);
        true
    }
}
fn learn(k: usize, p: Points, b: &mut Bill) -> Entry {
    let line = fit(&p, b).expect("complete source records");
    Entry {
        key: k,
        line,
        examples: p,
        primary: true,
    }
}
impl Fleet {
    fn coverage(&self) -> usize {
        (0..12)
            .filter(|&k| self.sites.iter().any(|site| site.lookup(k).is_some()))
            .count()
    }
    fn acquire(&mut self, key: usize, points: Points, arm: &str, ch: &mut Channel, b: &mut Bill) {
        let e = learn(key, points, b);
        if matches!(arm, "archive" | "adaptive") && ch.transmit(3, b) {
            self.archive.push(Entry {
                key,
                line: e.line,
                examples: vec![],
                primary: false,
            });
            b.maintenance += 1;
        }
        self.sites[key % 3].put(e, b);
    }
    fn replicate(&mut self, arm: &str, ch: &mut Channel, b: &mut Bill) {
        for k in 0..12 {
            let selected = match arm {
                "uniform" => k % 2 == 0,
                "protect" | "adaptive" | "pooled" => k < 6,
                _ => false,
            };
            let target = (k + 1) % 3;
            if !selected
                || self.sites[target].0.len() >= 6
                || self.sites[target].lookup(k).is_some()
            {
                continue;
            }
            if let Some(e) = self.sites[k % 3].lookup(k) {
                let mut copy = e.clone();
                if ch.transmit(3, b) {
                    copy.line = receive(e.line.packet(), b).unwrap();
                    copy.primary = false;
                    copy.examples.clear();
                    self.sites[target].put(copy, b);
                    self.copies += 1;
                }
            }
        }
    }
    fn find(&self, k: usize, owner: usize) -> Option<usize> {
        (0..3)
            .map(|i| (owner + i) % 3)
            .find(|&p| self.sites[p].lookup(k).is_some())
    }
    fn route(&mut self, request: Request, ch: &mut Channel, b: &mut Bill) -> Option<u8> {
        let Request {
            arm,
            key: k,
            owner,
            x,
            down,
        } = request;
        b.planning += 1;
        if let Some(e) = self.sites[owner].lookup(k) {
            b.work += 1;
            return Some(e.line.at(x));
        }
        if matches!(arm, "independent" | "one" | "descriptions")
            || !ch.open
            || down && arm == "repository"
        {
            return None;
        }
        let Some(peer) = self.find(k, k % 3) else {
            if let Some(e) = self.archive.iter().find(|e| e.key == k)
                && ch.transmit(3, b)
            {
                let mut copy = e.clone();
                copy.primary = false;
                copy.examples.clear();
                copy.line = receive(copy.line.packet(), b)?;
                let y = copy.line.at(x);
                self.sites[owner].put(copy, b);
                b.work += 1;
                self.copies += 1;
                return Some(y);
            }
            return None;
        };
        b.planning += 1;
        let e = self.sites[peer].lookup(k).unwrap();
        let caching = matches!(
            arm,
            "cache" | "exchange" | "raw" | "limited" | "selective" | "delay" | "restore"
        );
        let central = matches!(arm, "planner" | "lifelong" | "pooled");
        let install = (caching && (arm != "selective" || k < 6))
            || ((central || (arm == "adaptive" && k < 6)) && self.sites[owner].0.len() < 6);
        if arm == "raw" {
            if e.examples.is_empty() || !ch.transmit(1 + 2 * e.examples.len(), b) {
                return None;
            }
            let mut c = learn(k, e.examples.clone(), b);
            c.primary = false;
            let y = c.line.at(x);
            self.sites[owner].put(c, b);
            b.work += 1;
            self.copies += 1;
            return Some(y);
        }
        if !ch.transmit(if arm == "hierarchy" { 5 } else { 3 }, b) {
            return None;
        }
        let line = e.line;
        if install {
            let copy = Entry {
                line: receive(line.packet(), b)?,
                primary: false,
                examples: vec![],
                key: k,
            };
            self.sites[owner].put(copy, b);
            self.copies += 1;
        } else {
            self.remote += 1;
        }
        b.work += 1;
        Some(line.at(x))
    }
}
struct Request<'a> {
    arm: &'a str,
    key: usize,
    owner: usize,
    x: u8,
    down: bool,
}
struct Case<'a> {
    stage: usize,
    hazard: &'a str,
    price: usize,
}
impl Case<'_> {
    fn simulate(&self, s: u64, arm: &str, b: &mut Bill) -> Value {
        let start = b.loss();
        let good = b.correct;
        let bytes = b.bytes;
        let mut f = Fleet::default();
        let long = self.stage == 10;
        let mut phases = vec![];
        let mut last = start;
        let mut served = good;
        let mut immediate = None;
        let mut recovered = None;
        let mut ch = Channel {
            open: true,
            price: self.price,
            remaining: if arm == "limited" { 24 } else { usize::MAX },
        };
        let mut count = 0;
        for t in 0..if long { 448 } else { 96 } {
            let block = t / 32;
            let first = t % 32 == 0;
            let outage = block == 1 && self.hazard == "links";
            ch.open = if long {
                (3..8).contains(&block) || block >= 12
            } else {
                !outage && (arm != "delay" || t >= 48) && (arm != "restore" || t >= 24)
            };
            let available = if long {
                match block {
                    0 => 3,
                    1 => 5,
                    _ => 12,
                }
            } else {
                12
            };
            for key in count..available {
                if arm == "oracle" || arm == "one" && key % 3 != 0 {
                    continue;
                }
                let samples = truth(s, key).observe(4, b);
                f.acquire(key, samples, arm, &mut ch, b);
            }
            count = available;
            if first {
                if !long && block == 0 && matches!(self.stage, 8 | 9) {
                    f.replicate(arm, &mut ch, b);
                }
                if long && block == 4 {
                    if arm == "adaptive" {
                        for k in 0..count {
                            if let Some(p) = f.find(k, k % 3) {
                                let e = f.sites[p].lookup(k).unwrap();
                                if ch.transmit(3, b) {
                                    f.archive.push(Entry {
                                        key: k,
                                        line: receive(e.line.packet(), b).unwrap(),
                                        primary: false,
                                        examples: vec![],
                                    });
                                    b.maintenance += 1;
                                }
                            }
                        }
                    }
                    if matches!(arm, "adaptive" | "lifelong" | "exchange") {
                        f.replicate("protect", &mut ch, b);
                    }
                }
                if !long && block == 1 {
                    match self.hazard {
                        "site" => f.sites[0].0.clear(),
                        "random" => f.sites[draw(s, 999, 2) % 3].0.clear(),
                        "double" => {
                            f.sites[0].0.clear();
                            f.sites[1].0.clear();
                        }
                        "primary" => {
                            for site in &mut f.sites {
                                site.0.retain(|e| !e.primary)
                            }
                        }
                        _ => (),
                    }
                    immediate = Some(f.coverage());
                }
                if long && block == 6 {
                    f.sites[0].0.clear();
                    immediate = Some(f.coverage());
                }
                if long && block == 10 {
                    f.sites[1].0.clear();
                    f.archive.clear();
                }
            }
            let owner = if arm == "one" { 0 } else { t % 3 };
            let depth = if long {
                match block {
                    0..=4 => 1,
                    5..=6 => 2,
                    7..=12 => 3,
                    _ => 4,
                }
            } else if self.stage == 8 {
                3
            } else {
                2
            };
            let mut expected = input(s, t);
            let mut y = Some(expected);
            for j in 0..depth {
                let k = draw(s, 1000 + t, 4 + j) % available;
                expected = truth(s, k).at(expected);
                if let Some(v) = y {
                    if arm == "oracle" {
                        y = Some(expected);
                        continue;
                    }
                    let accessible = if long { block < 9 || k >= 6 } else { k >= 6 };
                    let recovery = if long {
                        block == 6 || block == 7 || block >= 11
                    } else {
                        self.stage >= 8 || self.stage == 7 && block == 2
                    };
                    if recovery
                        && accessible
                        && (arm != "independent" || k % 3 == owner)
                        && f.find(k, k % 3).is_none()
                        && arm != "one"
                    {
                        let p = truth(s, k).observe(4, b);
                        f.acquire(k, p, arm, &mut ch, b);
                        f.rebuilt += 1;
                    }
                    y = f.route(
                        Request {
                            arm,
                            key: k,
                            owner,
                            x: v,
                            down: block == 1 && self.hazard == "coordinator",
                        },
                        &mut ch,
                        b,
                    );
                }
            }
            b.score(y, expected);
            if t >= 32
                && immediate.is_some_and(|v| v < 12)
                && recovered.is_none()
                && f.coverage() == 12
            {
                recovered = Some(t);
            }
            if (t + 1) % 32 == 0 {
                let entries = f.sites.iter().map(|s| s.0.len()).sum::<usize>();
                b.storage += entries + f.archive.len();
                phases.push([b.loss() - last, b.correct - served, f.coverage(), entries]);
                last = b.loss();
                served = b.correct;
            }
        }
        json!({"loss":last-start,"correct":b.correct-good,"bytes":b.bytes-bytes,"hazard":self.hazard,"price":self.price,"phases":phases,"immediate":immediate,"recovered":recovered,"remote":f.remote,"copies":f.copies,"rebuilt":f.rebuilt})
    }
}
pub fn run(seed: u64, stage: &str) -> Value {
    let (i, names, hazards, prices): (usize, &[&str], &[&str], &[usize]) = match stage {
        "m3.7.6" => (
            6,
            &[
                "independent",
                "cache",
                "repository",
                "raw",
                "descriptions",
                "delegate",
                "delay",
                "restore",
                "limited",
                "selective",
            ],
            &["clean"],
            &[1, 12],
        ),
        "m3.7.7" => (
            7,
            &[
                "repository",
                "planner",
                "delegate",
                "hierarchy",
                "independent",
                "cache",
            ],
            &["clean", "coordinator", "site", "links"],
            &[1, 12],
        ),
        "m3.7.8" => (
            8,
            &[
                "protect",
                "pooled",
                "one",
                "independent",
                "delegate",
                "uniform",
                "cache",
            ],
            &["site"],
            &[1],
        ),
        "m3.7.9" => (
            9,
            &["protect", "uniform", "delegate", "archive", "cache"],
            &["site", "random", "links", "primary", "double"],
            &[1],
        ),
        "m3.7" => (
            10,
            &[
                "independent",
                "lifelong",
                "repository",
                "exchange",
                "hierarchy",
                "adaptive",
                "cache",
                "planner",
                "delegate",
                "oracle",
            ],
            &["life"],
            &[1],
        ),
        _ => panic!("unknown study"),
    };
    arms(names, |arm, b| {
        let mut cells = vec![];
        for &price in prices {
            for &hazard in hazards {
                cells.push(
                    Case {
                        stage: i,
                        hazard,
                        price,
                    }
                    .simulate(seed, arm, b),
                );
            }
        }
        json!(cells)
    })
}
#[test]
fn cut() {
    let mut f = Fleet::default();
    let mut b = Bill::default();
    let mut ch = Channel {
        open: true,
        price: 1,
        remaining: 6,
    };
    f.acquire(0, vec![(0, 1), (1, 2)], "delegate", &mut ch, &mut b);
    ch.open = false;
    let req = || Request {
        arm: "delegate",
        owner: 1,
        key: 0,
        x: 2,
        down: false,
    };
    assert_eq!(f.route(req(), &mut ch, &mut b), None);
    ch.open = true;
    assert_eq!(f.route(req(), &mut ch, &mut b), Some(3));
    assert_eq!(b.bytes, 3);
}
