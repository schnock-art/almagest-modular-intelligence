use super::*;
use std::collections::BTreeSet;

#[derive(Default, serde::Serialize)]
struct Bill {
    training: usize,
    work: usize,
    planning: usize,
    validation: usize,
    bytes: usize,
    communication: usize,
    maintenance: usize,
    errors: usize,
    delegated: usize,
    imports: usize,
    refusals: usize,
    builds: usize,
}
impl Bill {
    fn send(&mut self, n: usize, price: usize) {
        self.bytes += n;
        self.communication += n * price;
    }
    fn total(&self) -> usize {
        self.training
            + self.work
            + self.planning
            + self.validation
            + self.communication
            + self.maintenance
            + 200 * self.errors
    }
}
fn coverage(books: &[Library]) -> [usize; 3] {
    let keys: BTreeSet<_> = books.iter().flatten().collect();
    let unique = books
        .iter()
        .filter(|book| {
            book.iter()
                .any(|k| books.iter().filter(|b| b.contains(k)).count() == 1)
        })
        .count();
    [
        keys.len(),
        books.iter().map(Vec::len).sum::<usize>() - keys.len(),
        unique,
    ]
}
struct Group {
    books: Vec<Library>,
    load: Vec<usize>,
    links: Vec<Vec<usize>>,
    cap: usize,
    bill: Bill,
    price: usize,
}
impl Group {
    fn new(n: usize, cap: usize, price: usize) -> Self {
        Self {
            books: vec![vec![]; n],
            load: vec![0; n],
            links: vec![vec![0; 13]; n],
            cap,
            bill: Bill::default(),
            price,
        }
    }
    fn import(&mut self, to: usize, key: usize, value: usize) {
        self.bill.send(1, self.price);
        self.bill.validation += 1;
        if value != key {
            self.bill.refusals += 1;
            return;
        }
        if !self.books[to].contains(&key) {
            self.bill.imports += 1;
            self.bill.maintenance += 1 + usize::from(self.books[to].len() == self.cap);
            insert(&mut self.books[to], key, self.cap, false);
        }
    }
    fn reset(&mut self, id: usize, keep_links: bool) {
        self.books[id].clear();
        if !keep_links {
            self.links[id].fill(0);
            for row in &mut self.links {
                for x in row {
                    if *x == id + 1 {
                        *x = 0;
                    }
                }
            }
        }
    }
    fn step(&mut self, job: Request) -> usize {
        let Request {
            arm,
            owner,
            k,
            x,
            online,
            bad,
            ring,
        } = job;
        let n = self.books.len();
        let mut target = owner;
        let b = &mut self.bill;
        b.planning += 1;
        if arm == "assigned" {
            target = (k - 1) % n;
        }
        let pool = matches!(arm, "central" | "state" | "single" | "oracle");
        let searchable = matches!(
            arm,
            "delegate"
                | "identical"
                | "ordered"
                | "special"
                | "random_history"
                | "exchange"
                | "demand"
                | "selective"
                | "registry"
                | "summaries"
                | "sync"
                | "descriptions"
                | "gradual"
                | "links"
                | "none"
                | "inherit"
                | "records"
                | "simultaneous"
        );
        if online && searchable && !self.books[owner].contains(&k) {
            let hint = self.links[owner][k];
            let mut peers: Vec<_> = (1..n).map(|d| (owner + d) % n).collect();
            if ring {
                peers.truncate(1);
            }
            if arm == "summaries" && hint == 0 {
                peers.clear();
            }
            if hint > 0 {
                peers.sort_by_key(|&p| usize::from(p + 1 != hint));
            }
            for p in peers {
                b.planning += 1;
                b.send(2, self.price);
                if self.books[p].contains(&k) {
                    self.links[owner][k] = p + 1;
                    if matches!(arm, "demand" | "exchange" | "selective") {
                        if arm != "selective" || self.price < 6 {
                            self.import(owner, k, if bad { k + 1 } else { k });
                        }
                    } else if arm != "descriptions" && 2 * self.price < 24 {
                        target = p;
                    }
                    break;
                }
            }
        }
        let b = &mut self.bill;
        let external = target != owner;
        if external {
            b.send(2, self.price);
            b.delegated += 1;
        }
        let book = &mut self.books[target];
        let fast = arm != "oracle" || book.contains(&k);
        if fast {
            let price = insert(book, k, self.cap, arm == "central");
            b.builds += usize::from(price > 0);
            b.maintenance += price;
        }
        self.load[target] += 1;
        b.work += if fast { 4 } else { 60 };
        let mut y = apply(k, x, fast);
        if external {
            if bad {
                y = (y + 1) % 181;
            }
            b.validation += 4;
            let check = apply(k, x, true);
            if y != check {
                b.refusals += 1;
                y = check;
            }
        }
        if online && matches!(arm, "sync" | "periodic" | "summaries") {
            for p in 0..n {
                if p == owner {
                    continue;
                }
                if arm == "summaries" {
                    self.bill.send(1, self.price);
                    self.links[p][k] = owner + 1;
                } else if arm == "sync" {
                    self.import(p, k, if bad { k + 1 } else { k });
                }
            }
        }
        if pool {
            debug_assert_eq!(n, 1);
        }
        self.bill.errors += usize::from(y != (x + k) % 181);
        y
    }
}
struct Request<'a> {
    arm: &'a str,
    owner: usize,
    k: usize,
    x: usize,
    online: bool,
    bad: bool,
    ring: bool,
}
struct Scenario<'a> {
    stage: usize,
    name: &'a str,
    n: usize,
    cap: usize,
    price: usize,
    reverse: bool,
}
impl Scenario<'_> {
    fn job(&self, seed: u64, i: usize) -> (usize, Library) {
        let phase = i / 64;
        let base = (i + draw(seed, 0, 21) % self.n) % self.n;
        let owner = if self.reverse {
            self.n - 1 - base
        } else {
            base
        };
        let mut keys = vec![];
        for j in 0..if self.stage == 9 && phase < 4 { 1 } else { 2 } {
            let r = draw(seed, i + 512, j);
            let k = match self.stage {
                6 => match self.name {
                    "redundant" => 1 + r % 2,
                    "rapid" => 1 + r % 12,
                    "shift" if i >= 96 => 7 + r % 6,
                    _ => 1 + r % 6,
                },
                7 => match self.name {
                    "aligned" => 1 + r % 2,
                    "specialised" => 1 + 2 * owner + r % 2,
                    _ => 1 + (r % 4 + i / 24) % 10,
                },
                8 if self.name == "shift" && i >= 120 => 7 + r % 6,
                9 => match phase {
                    0 => 1 + r % 2,
                    2 => 1 + owner * 2 + r % 2,
                    6..=10 => 7 + r % 6,
                    _ => 1 + r % 6,
                },
                _ => 1 + r % 6,
            };
            keys.push(k);
        }
        (owner, keys)
    }
    fn simulate(&self, seed: u64, arm: &str) -> Value {
        let pooled = matches!(arm, "single" | "central" | "oracle" | "state");
        let mut g = if pooled {
            Group::new(1, self.cap * self.n, self.price)
        } else {
            Group::new(self.n, self.cap, self.price)
        };
        let jobs = match self.stage {
            8 => 240,
            9 => 768,
            10 => 384,
            _ => 192,
        };
        let stream: Vec<_> = (0..jobs).map(|i| self.job(seed, i)).collect();
        if self.stage == 6 {
            // Three identical frequency histograms, with order or partition varied.
            for i in 0..96 {
                let w = i / 32;
                let t = i % 32;
                let k = match arm {
                    "ordered" => 1 + (t + 2 * w) % 32 % 6,
                    "random_history" => 1 + (t * ([3, 5, 7][w]) + draw(seed, w, 11) % 32) % 32 % 6,
                    _ => 1 + t % 6,
                };
                let id = if pooled {
                    0
                } else if matches!(arm, "special" | "exchange") {
                    (k - 1) / 2
                } else {
                    w
                };
                g.bill.training += 5 + insert(&mut g.books[id], k, g.cap, arm == "central");
            }
            if arm == "oracle" {
                let mut keys: Vec<_> = (1..=12).collect();
                keys.sort_by_key(|k| {
                    std::cmp::Reverse(
                        stream
                            .iter()
                            .flat_map(|(_, v)| v)
                            .filter(|a| *a == k)
                            .count(),
                    )
                });
                keys.truncate(g.cap);
                g.books[0] = keys;
                g.bill.training += 24 * g.cap + jobs * 2;
            }
        }
        let mut phases = vec![];
        let mut last = 0;
        let mut removed = None;
        let mut retained = None;
        let mut mid = [0; 3];
        let mut snapshots = vec![];
        let mut original = BTreeSet::new();
        let mut lineage: Vec<Library> = vec![];
        let mut initial_links: Vec<Library> = vec![];
        let mut continuity = vec![];
        for (i, (base, keys)) in stream.into_iter().enumerate() {
            let block = i / 64;
            if self.stage == 9 && i == 320 {
                g.cap = if pooled { 3 } else { 1 };
                for l in &mut g.books {
                    while l.len() > g.cap {
                        l.remove(0);
                        g.bill.maintenance += 1;
                    }
                }
            }
            if self.stage == 9 && i == 384 {
                g.cap = if pooled { 6 } else { 2 };
            }
            if (self.stage == 9 && i == 512)
                || (self.stage == 7 && i == 128)
                || (self.stage == 8 && i == 160)
            {
                let id = if self.stage == 7 {
                    g.load.len() - 1
                } else {
                    (0..g.load.len()).max_by_key(|&p| g.load[p]).unwrap()
                };
                removed = Some(id);
                if pooled {
                    let lost = self.cap;
                    g.cap -= lost;
                    while g.books[0].len() > g.cap {
                        g.books[0].remove(0);
                        g.bill.maintenance += 1;
                    }
                    if self.stage == 8 {
                        g.cap += lost;
                    }
                } else {
                    g.reset(id, false);
                    if self.stage != 8 {
                        g.books.remove(id);
                        g.load.remove(id);
                        g.links.remove(id);
                        for row in &mut g.links {
                            row.fill(0);
                        }
                    }
                }
            }
            if self.stage == 9 && i == 576 {
                if pooled {
                    g.cap += 2;
                } else {
                    g.books.push(vec![]);
                    g.load.push(0);
                    g.links.push(vec![0; 13]);
                }
            }
            if self.stage == 10 {
                if i == 192 {
                    lineage = g.books.clone();
                    initial_links = g.links.clone();
                    original = g.books.iter().flatten().copied().collect();
                    if arm == "records" {
                        snapshots = g.books.clone();
                        g.bill.maintenance += snapshots.iter().map(Vec::len).sum::<usize>();
                    }
                }
                let simultaneous = matches!(arm, "simultaneous" | "links");
                if arm != "none"
                    && (192..288).contains(&i)
                    && (i - 192).is_multiple_of(32)
                    && (!simultaneous || i == 192)
                {
                    let id = (i - 192) / 32;
                    for p in if simultaneous { 0..self.n } else { id..id + 1 } {
                        let old = if arm == "records" {
                            snapshots[p].clone()
                        } else {
                            g.books[p].clone()
                        };
                        g.reset(p, arm == "links");
                        match arm {
                            "records" => lineage[p] = snapshots[p].clone(),
                            "inherit" => (),
                            _ => lineage[p].clear(),
                        }
                        if matches!(arm, "inherit" | "records") {
                            for k in old {
                                g.import(p, k, k);
                            }
                        }
                    }
                    if simultaneous || id == 2 {
                        retained = Some(
                            original
                                .iter()
                                .filter(|k| g.books.iter().any(|l| l.contains(k)))
                                .count(),
                        );
                    }
                }
                if arm == "none" && i == 256 {
                    retained = Some(
                        original
                            .iter()
                            .filter(|k| g.books.iter().any(|l| l.contains(k)))
                            .count(),
                    );
                }
            }
            if self.stage == 10 && [192, 224, 256, 383].contains(&i) {
                let links = initial_links
                    .iter()
                    .flatten()
                    .zip(g.links.iter().flatten())
                    .filter(|(a, b)| **a != 0 && a == b)
                    .count();
                let surviving: BTreeSet<_> = lineage.iter().flatten().collect();
                continuity.push([i, links, surviving.len(), coverage(&g.books)[0]]);
            }
            let n = g.books.len();
            let owner = if arm == "random" {
                draw(seed, i, 18) % n
            } else {
                base % n
            };
            let online = match self.stage {
                9 => (3..7).contains(&block) || block >= 10,
                10 => arm != "isolation" || i < 192,
                _ => true,
            };
            let policy = if arm == "isolation" && self.stage == 10 {
                "gradual"
            } else {
                arm
            };
            let mut x = draw(seed, i, 17) % 181;
            for k in keys {
                let bad = matches!(self.name, "unreliable" | "volatile")
                    && draw(seed, i, 8 + k).is_multiple_of(5);
                x = g.step(Request {
                    arm: policy,
                    owner,
                    k,
                    x,
                    online,
                    bad,
                    ring: self.price == 12 && self.stage == 8,
                });
                if self.stage == 10 && i >= 192 {
                    for (row, live) in lineage.iter_mut().zip(&g.books) {
                        row.retain(|k| live.contains(k));
                    }
                }
            }
            if arm == "periodic" && i % 16 == 15 {
                for p in 0..n {
                    if let Some(&k) = g.books[p].last() {
                        g.import((p + 1) % n, k, k);
                    }
                }
            }
            if i + 1 == jobs / 2 {
                mid = coverage(&g.books);
            }
            if (i + 1) % 64 == 0 || i + 1 == jobs {
                let cost = g.bill.total();
                phases.push(json!([cost - last, coverage(&g.books)]));
                last = cost;
            }
        }
        json!({"loss":last,"bill":g.bill,"load":g.load,"mid":mid,"phases":phases,"removed":removed,"continuity":continuity,"retained":retained,"books":g.books})
    }
}

pub fn run(stage: &str, seed: u64) -> Value {
    let index = match stage {
        "m3.6.6" => 6,
        "m3.6.7" => 7,
        "m3.6.8" => 8,
        "m3.6" => 9,
        "m3.6-continuity" => 10,
        _ => panic!("unknown stage"),
    };
    let mut cases = vec![];
    let mut add = |name, n, cap, price, reverse| {
        cases.push(Scenario {
            stage: index,
            name,
            n,
            cap,
            price,
            reverse,
        })
    };
    let arms: &[&str] = match index {
        6 => {
            for name in ["complement", "redundant", "rapid", "unreliable", "shift"] {
                add(name, 3, 2, 1, false);
            }
            &[
                "single",
                "identical",
                "ordered",
                "special",
                "random_history",
                "exchange",
                "central",
                "oracle",
            ]
        }
        7 => {
            for n in [2, 4] {
                for name in ["aligned", "specialised", "volatile"] {
                    add(
                        name,
                        n,
                        2,
                        if name == "specialised" { 12 } else { 1 },
                        false,
                    );
                }
            }
            &[
                "isolation",
                "descriptions",
                "demand",
                "periodic",
                "selective",
                "summaries",
                "registry",
                "sync",
                "state",
            ]
        }
        8 => {
            for cap in [2, 6] {
                for name in ["stable", "shift"] {
                    for price in [1, 12] {
                        for rev in [false, true] {
                            add(name, 3, cap, price, rev);
                        }
                    }
                }
            }
            &["independent", "delegate", "assigned", "central", "random"]
        }
        9 => {
            add("life", 3, 2, 1, false);
            &["single", "central", "delegate", "isolation", "exchange"]
        }
        _ => {
            add("replacement", 3, 2, 1, false);
            &[
                "none",
                "gradual",
                "simultaneous",
                "isolation",
                "inherit",
                "records",
                "links",
            ]
        }
    };
    let mut out = json!({});
    for &arm in arms {
        let start = Instant::now();
        let cells: Vec<_> = cases.iter().map(|c| c.simulate(seed, arm)).collect();
        let loss: u64 = cells.iter().map(|c| c["loss"].as_u64().unwrap()).sum();
        let errors: u64 = cells
            .iter()
            .map(|c| c["bill"]["errors"].as_u64().unwrap())
            .sum();
        out[arm] = json!({"loss":loss,"errors":errors,"cells":cells,"ns":start.elapsed().as_nanos() as u64});
    }
    out
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn corrupt_reply() {
        let mut g = Group::new(2, 2, 1);
        g.books[1].push(3);
        for arm in ["delegate", "exchange"] {
            assert_eq!(
                g.step(Request {
                    arm,
                    owner: 0,
                    k: 3,
                    x: 179,
                    online: true,
                    bad: true,
                    ring: false
                }),
                1
            );
        }
        assert_eq!(g.bill.refusals, 2);
        assert_eq!(g.bill.errors, 0);
        assert!(g.bill.bytes > 0);
    }
    #[test]
    fn continuity() {
        let v = run("m3.6-continuity", 15);
        assert_eq!(v["simultaneous"]["cells"][0]["retained"], 0);
        assert_eq!(v["links"]["cells"][0]["retained"], 0);
    }
}

pub fn matched(seed: u64) -> Value {
    let mut rows = json!({});
    for size in [6, 12] {
        for arm in ["same", "same_local", "diverse", "diverse_local", "central"] {
            let pooled = arm == "central";
            let mut g = if pooled {
                Group::new(1, 6, 1)
            } else {
                Group::new(3, 2, 1)
            };
            for w in 0..3 {
                let shift = draw(seed, 0, 31) + if arm.starts_with("diverse") { 2 * w } else { 0 };
                for t in 0..30 {
                    let k = 1 + (t + shift) % 6;
                    g.bill.training +=
                        5 + insert(&mut g.books[if pooled { 0 } else { w }], k, g.cap, pooled);
                }
            }
            let initial = coverage(&g.books);
            for i in 0..192 {
                let mut x = draw(seed, i, 17) % 181;
                for j in 0..2 {
                    let k = 1 + draw(seed, i + 512, j) % size;
                    x = g.step(Request {
                        arm: if pooled { "central" } else { "delegate" },
                        owner: i % g.books.len(),
                        k,
                        x,
                        online: !arm.ends_with("_local"),
                        bad: false,
                        ring: false,
                    });
                }
            }
            rows[format!("{arm}_{size}")] = json!({"loss":g.bill.total(),"errors":g.bill.errors,"bill":g.bill,"initial":initial,"end":coverage(&g.books)});
        }
    }
    for (prefix, result) in [
        ("jitter", crate::individual::monitor(seed, true)),
        ("random", crate::individual::control(seed, true)),
    ] {
        for (k, v) in result.as_object().unwrap() {
            rows[format!("{prefix}_{k}")] = v.clone();
        }
    }
    rows
}

#[test]
fn matched_exposure() {
    let r = matched(7);
    assert_eq!(r["same_6"]["initial"][0], 2);
    assert_eq!(r["diverse_6"]["initial"][0], 6);
    assert_eq!(
        r["same_6"]["bill"]["training"],
        r["diverse_6"]["bill"]["training"]
    );
    assert_eq!(r["diverse_local_6"]["bill"]["bytes"], 0);
}
