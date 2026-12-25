//! All scores here are terminal probes. Predictions cannot depend on a score.
use super::*;
type Table = [Option<u8>; 48];
const EMPTY: Table = [None; 48];
fn symbols(seed: u64) -> [u8; 48] {
    std::array::from_fn(|j| (draw(seed, j, 7) % 16) as u8)
}
fn probe(predictions: Table, truth: &[u8; 48], b: &mut Bill) -> usize {
    let start = b.correct;
    for (y, &v) in predictions.into_iter().zip(truth) {
        b.work += usize::from(y.is_some());
        b.score(y, v);
    }
    b.correct - start
}
pub fn retain(s: u64) -> Value {
    let source = symbols(s);
    arms(
        &[
            "none",
            "exact",
            "pairs",
            "packed",
            "partial",
            "directory",
            "backup",
        ],
        |arm, b| {
            b.obs += 48;
            let mut recovered = EMPTY;
            match arm {
                "exact" => {
                    b.storage += 48;
                    recovered = source.map(Some);
                }
                "pairs" => {
                    let data: Vec<_> = source.iter().enumerate().collect();
                    b.storage += 96;
                    for (j, &v) in data {
                        recovered[j] = Some(v);
                        b.work += 1;
                    }
                }
                "packed" => {
                    let packed: Vec<_> = source
                        .as_chunks::<2>()
                        .0
                        .iter()
                        .map(|a| a[0] + 16 * a[1])
                        .collect();
                    b.storage += packed.len();
                    b.work += 72;
                    for (j, x) in packed.into_iter().enumerate() {
                        recovered[2 * j] = Some(x % 16);
                        recovered[2 * j + 1] = Some(x / 16);
                    }
                }
                "partial" => {
                    b.storage += 24;
                    for j in 0..24 {
                        recovered[j] = Some(source[j]);
                    }
                }
                "directory" => {
                    b.storage += 48;
                    let links: Vec<_> = (0..48).map(|i| i % 3).collect();
                    std::hint::black_box(links);
                }
                "backup" => {
                    b.storage += 96;
                    b.send(48, 1);
                    let copy = source;
                    recovered = copy.map(Some);
                }
                _ => (),
            }
            let unknown = recovered.iter().filter(|x| x.is_none()).count();
            if unknown > 0 {
                let left = recovered.map(|x| x.unwrap_or(0));
                let right = recovered.map(|x| x.unwrap_or(1));
                assert_ne!(left, right);
            }
            probe(recovered, &source, b);
            json!({"underdetermined":unknown})
        },
    )
}

#[derive(Clone)]
struct Population {
    owners: [Table; 3],
    copies: [Table; 3],
    low: [Table; 3],
    high: [Table; 3],
    archive: Table,
    links: [u8; 48],
    edges: [[bool; 4]; 48],
}
impl Default for Population {
    fn default() -> Self {
        Self {
            owners: [EMPTY; 3],
            copies: [EMPTY; 3],
            low: [EMPTY; 3],
            high: [EMPTY; 3],
            archive: EMPTY,
            links: [0; 48],
            edges: [[false; 4]; 48],
        }
    }
}
impl Population {
    fn observe(&mut self, source: [u8; 48], arm: &str, b: &mut Bill) {
        b.obs += 48;
        b.storage += 48;
        for (j, v) in source.into_iter().enumerate() {
            let p = j % 3;
            self.owners[p][j] = Some(v);
            self.links[j] = p as u8;
            match arm {
                "archive" => {
                    self.archive[j] = Some(v);
                    b.storage += 1;
                    b.send(1, 1);
                }
                "redundant" => {
                    self.copies[(p + 1) % 3][j] = Some(v);
                    b.storage += 1;
                    b.send(1, 1);
                }
                "fragments" => {
                    self.low[p][j] = Some(v % 4);
                    self.high[(p + 1) % 3][j] = Some(v / 4);
                    b.storage += 2;
                    b.send(1, 1);
                }
                "edges" => {
                    self.edges[j] = std::array::from_fn(|i| v & (1 << i) != 0);
                    b.work += 4;
                }
                _ => (),
            }
        }
        if arm == "edges" {
            b.storage += 24;
        }
        if arm == "links" {
            b.storage += 48;
        }
        if arm == "fragments" {
            self.owners = [EMPTY; 3];
        }
    }
    fn replace(&mut self, p: usize, arm: &str, b: &mut Bill) {
        let old = std::mem::replace(&mut self.owners[p], EMPTY);
        match arm {
            "inherit" => {
                self.owners[p] = old;
                b.maintenance += 16;
            }
            "exchange" | "demonstrate" => {
                for j in (p..48).step_by(3) {
                    b.send(if arm == "exchange" { 1 } else { 2 }, 1);
                    b.work += usize::from(arm == "demonstrate");
                    self.owners[p][j] = old[j];
                }
            }
            "redundant" => {
                self.copies[p] = EMPTY;
                for j in (p..48).step_by(3) {
                    self.owners[p][j] = self.copies[(p + 1) % 3][j];
                    b.send(1, 1);
                }
                for j in ((p + 2) % 3..48).step_by(3) {
                    self.copies[p][j] = self.owners[(p + 2) % 3][j];
                    b.send(1, 1);
                }
            }
            "fragments" => {
                b.send(32, 1);
                let packets = (self.low[p], self.high[p]);
                self.low[p] = EMPTY;
                self.high[p] = EMPTY;
                (self.low[p], self.high[p]) = packets;
            }
            _ => (),
        }
    }
    fn answers(&self, arm: &str) -> Table {
        std::array::from_fn(|j| {
            let p = j % 3;
            match arm {
                "edges" => Some(
                    self.edges[j]
                        .iter()
                        .enumerate()
                        .map(|(i, &v)| u8::from(v) << i)
                        .sum(),
                ),
                "links" => self.owners[self.links[j] as usize][j],
                "archive" => self.owners[p][j].or(self.archive[j]),
                "fragments" => Some(self.low[p][j]? + 4 * self.high[(p + 1) % 3][j]?),
                _ => self.owners[p][j],
            }
        })
    }
}
pub fn replace(s: u64) -> Value {
    let source = symbols(s);
    arms(
        &[
            "none",
            "inherit",
            "exchange",
            "archive",
            "links",
            "redundant",
            "fragments",
            "demonstrate",
            "reset",
            "edges",
        ],
        |arm, b| {
            let mut group = Population::default();
            group.observe(source, arm, b);
            let mut phases = vec![];
            for p in 0..3 {
                if arm == "reset" {
                    group = Population::default();
                } else {
                    group.replace(p, arm, b);
                }
                let mut y = group.answers(arm);
                if arm == "reset" {
                    assert_eq!(y, EMPTY);
                }
                if arm == "fragments" {
                    b.send(48, 1);
                    b.work += 48;
                }
                if arm == "edges" {
                    b.work += 192;
                }
                if arm == "archive" {
                    b.send(16 * (p + 1), 1);
                }
                let good = probe(y, &source, b);
                let original = if matches!(arm, "reset" | "fragments") {
                    0
                } else {
                    16 * (2 - p)
                };
                phases.push([original, good]);
                y.fill(None);
            }
            let mut intervention = group.clone();
            intervention.edges = [[false; 4]; 48];
            intervention.links = [0; 48];
            let zero = source.iter().filter(|&&v| v == 0).count();
            let after_cut = intervention
                .answers(arm)
                .into_iter()
                .zip(source)
                .filter(|(y, v)| *y == Some(*v))
                .count();
            let erased = Population::default().answers("none");
            assert_eq!(erased, EMPTY);
            json!({"phases":phases,"zero":zero,"cut":after_cut,"erased":0})
        },
    )
}
struct Opaque([u8; 48]);
impl Opaque {
    fn call(&self, j: usize) -> u8 {
        self.0[j]
    }
}
fn query(model: &Opaque, b: &mut Bill) -> Table {
    std::array::from_fn(|j| {
        b.work += 1;
        Some(model.call(j))
    })
}
fn update(state: &mut Table, labels: &[(usize, u8)], b: &mut Bill) {
    for &(j, v) in labels {
        b.obs += 1;
        b.validation += 1;
        if state[j] != Some(v) {
            state[j] = Some(v);
            b.maintenance += 1;
        }
    }
}
pub fn origin(s: u64) -> Value {
    let source = symbols(s);
    let changed = std::array::from_fn(|j| (source[j] + u8::from(j % 4 == 0)) % 16);
    arms(&["teach", "none", "intact", "use"], |arm, b| {
        b.obs += 48;
        let mut model = (arm != "none").then_some(Opaque(source));
        let copy = match arm {
            "teach" => {
                let table = query(model.as_ref().unwrap(), b);
                b.send(96, 1);
                b.storage += 48;
                table
            }
            "intact" => {
                b.storage += 96;
                source.map(Some)
            }
            _ => EMPTY,
        };
        if arm != "use" {
            model = None;
        }
        let live = model.as_ref().map_or(copy, |m| query(m, b));
        let initial = probe(live, &source, b);
        let independent = probe(copy, &source, b);
        let mut repaired = vec![];
        for count in [0, 4, 48] {
            let labels: Vec<_> = (0..count)
                .map(|i| {
                    let j = if count == 4 { i * 4 } else { i };
                    (j, changed[j])
                })
                .collect();
            let mut state = live;
            update(&mut state, &labels, b);
            repaired.push(probe(state, &changed, b));
        }
        json!({"initial":initial,"independent":independent,"repaired":repaired})
    })
}
#[test]
fn no_label_channel() {
    let mut g = Population::default();
    let mut h = g.clone();
    g.observe([2; 48], "links", &mut Bill::default());
    h.observe([14; 48], "links", &mut Bill::default());
    for p in 0..3 {
        g.replace(p, "links", &mut Bill::default());
        h.replace(p, "links", &mut Bill::default());
    }
    assert_eq!(g.answers("links"), EMPTY);
    assert_eq!(g.answers("links"), h.answers("links"));
}
