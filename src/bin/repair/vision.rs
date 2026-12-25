use crate::{net::*, world::draw};
use serde_json::{Value, json};
use std::{collections::HashSet, time::Instant};

fn features(p: &[u8; 400]) -> [f64; 4] {
    let (mut l, mut r, mut t, mut b) = (20, 0, 20, 0);
    for (i, &v) in p.iter().enumerate() {
        if v > 150 {
            l = l.min(i % 20);
            r = r.max(i % 20);
            t = t.min(i / 20);
            b = b.max(i / 20)
        }
    }
    let axis = (l..=r).filter(|x| p[(t + b) / 2 * 20 + x] > 150).count()
        + (t..=b).filter(|y| p[y * 20 + (l + r) / 2] > 150).count();
    let (mut dx, mut dy) = (0., 0.);
    for y in 0..6 {
        for x in 0..6 {
            let i = y * 20 + x;
            if x > 0 {
                dx += p[i].abs_diff(p[i - 1]) as f64
            }
            if y > 0 {
                dy += p[i].abs_diff(p[i - 20]) as f64
            }
        }
    }
    [
        0.25 * (2. * axis as f64 / (r - l + b - t + 2) as f64 - 1.),
        dx / 750. - 1.,
        dy / 750. - 1.,
        (p.iter().map(|&v| v as f64).sum::<f64>() / 400. - 70.) / 50.,
    ]
}
struct Images {
    stress: bool,
    grouped: bool,
    seed: u64,
    seen: HashSet<[u8; 400]>,
}
impl Images {
    fn batch(&mut self, start: usize, n: usize, kind: usize) -> Vec<Example> {
        (start..start + n)
            .map(|i| {
                let random = |k| draw(self.seed, i * 8 + k / 64, k % 64);
                let y = kind == 0 && i % 2 == 0;
                let texture =
                    kind != 0 || y != (!(self.stress && start == 0) && random(0) % 100 >= 98);
                let (cx, cy, radius) = if self.grouped {
                    geometry(self.seed, i, random(1))
                } else {
                    (7 + random(1) % 6, 7 + random(2) % 6, 3 + random(3) % 3)
                };
                let pixels = std::array::from_fn(|j: usize| {
                    let (x, z) = (j % 20, j / 20);
                    let a = x.abs_diff(cx);
                    let b = z.abs_diff(cy);
                    let shape = if y {
                        a.min(b) == 0 && a.max(b) <= radius
                    } else {
                        a.max(b) == radius
                    };
                    let phase = match kind {
                        2 => x / 2,
                        3 => z,
                        _ => x,
                    };
                    let level = if shape {
                        220
                    } else if !texture {
                        50
                    } else if phase % 2 == 0 {
                        75
                    } else {
                        25
                    };
                    (level + random(4 + j) % 11 - 5) as u8
                });
                assert!(self.seen.insert(pixels), "duplicate image");
                Example {
                    x: features(&pixels),
                    y,
                    aux: texture,
                    offset: 0.,
                }
            })
            .collect()
    }
}
fn metrics(n: &Net, ordinary: &[Example], sets: &[Vec<Example>], required: usize) -> Value {
    let now = Instant::now();
    let logits: Vec<_> = ordinary.iter().map(|e| n.logits(e)[0]).collect();
    let ns = now.elapsed().as_nanos() as u64;
    let mut pos: Vec<_> = ordinary
        .iter()
        .zip(&logits)
        .filter_map(|(e, &v)| e.y.then_some(v))
        .collect();
    pos.sort_by(|a, b| b.total_cmp(a));
    let cutoff = if required == 0 {
        f64::INFINITY
    } else {
        pos[required - 1]
    };
    let tp = pos.iter().filter(|&&v| v >= 0.).count();
    let fp = ordinary
        .iter()
        .zip(&logits)
        .filter(|(e, v)| !e.y && **v >= 0.)
        .count();
    let brier = ordinary
        .iter()
        .zip(&logits)
        .map(|(e, &z)| (sigmoid(z) - f64::from(e.y)).powi(2))
        .sum::<f64>()
        / ordinary.len() as f64;
    let count = |cut| {
        sets.iter()
            .map(|set| set.iter().filter(|e| n.logits(e)[0] >= cut).count())
            .collect::<Vec<_>>()
    };
    json!({"tp":tp,"fp":fp,"brier":brier,"default":count(0.),"matched":count(cutoff),"matched_tp":pos.iter().filter(|&&v|v>=cutoff).count(),"ns":ns})
}
fn recall(n: &Net, data: &[Example]) -> usize {
    data.iter().filter(|e| e.y && n.logits(e)[0] >= 0.).count()
}
fn geometry(seed: u64, i: usize, draw: usize) -> (usize, usize, usize) {
    let (start, width) = match i / 1000 {
        0 => (0, 40),
        1 => (40, 8),
        2 => (48, 8),
        3 => (56, 8),
        4 => (64, 16),
        _ => (80, 28),
    };
    let id = (37 * (start + draw % width) + seed as usize) % 108;
    (7 + id % 6, 7 + id / 6 % 6, 3 + id / 36)
}
pub fn run(seed: u64, grouped: bool, stress: bool) -> Value {
    let mut images = Images {
        stress,
        grouped,
        seed,
        seen: HashSet::new(),
    };
    let train = images.batch(0, 512, 0);
    let mut base = Net::init(seed + 10000);
    base.train(&train, 32, true);
    let anchors = images.batch(3000, 32, 0);
    let ordinary = images.batch(4000, 64, 0);
    let mut repair = vec![];
    let mut cal = vec![];
    let mut rounds = vec![];
    let mut previous = base.clone();
    for stage in 1..=2 {
        let batch = images.batch(1000 * stage, 16, stage);
        let faults = previous.errors(&batch);
        repair.extend(batch.clone());
        cal.extend(images.batch(4000 + stage * 100, 32, stage));
        let now = Instant::now();
        let mut neutral = batch.clone();
        for e in &mut neutral {
            e.x[1] = 0.;
            e.x[2] = 0.;
        }
        let witness = previous.errors(&neutral);
        let mut probe = repair.clone();
        probe.extend_from_slice(&anchors);
        let blocked = conflict(&base, &probe);
        let mut models = variants(&base, &repair, &anchors);
        let winner = if faults >= 4 && !blocked {
            models
                .iter()
                .filter(|(_, m)| {
                    recall(m, &ordinary) >= recall(&base, &ordinary)
                        && m.errors(&ordinary) <= base.errors(&ordinary)
                })
                .min_by_key(|(_, m)| (m.errors(&cal), m.change(&base).0))
                .unwrap()
                .clone()
        } else {
            ("retain", previous.clone())
        };
        let repair_ns = now.elapsed().as_nanos() as u64;
        previous = winner.1.clone();
        let mut mined: Vec<_> = repair
            .iter()
            .copied()
            .filter(|e| base.logits(e)[0] >= 0.)
            .collect();
        mined.extend_from_slice(&anchors);
        let mut mining = base.clone();
        mining.train(&mined, 16, true);
        models.push(("mining", mining));
        let mut fresh = Net::init(seed + 10000);
        let mut combined = train.clone();
        combined.extend_from_slice(&repair);
        fresh.train(&combined, 32, true);
        models.push(("retrain", fresh));
        models.push(("selected", winner.1));
        rounds.push((models,json!({"choice":winner.0,"faults":faults,"neutral":witness,"blocked":blocked,"repair_ns":repair_ns,
 "mining_rows":mined.len()*16,"edited":previous,"changed":previous.change(&base)})));
    }
    // No final pixels are materialised until both decisions are frozen.
    let test = images.batch(5000, 512, 0);
    let sets: Vec<_> = (1..=3)
        .map(|i| images.batch(5000 + 1000 * i, 128, i))
        .collect();
    let mut out = json!({"original":base,"images":images.seen.len(),"model_seed":seed+10000});
    let required = recall(&base, &test);
    for (stage, (models, mut row)) in rounds.into_iter().enumerate() {
        for (name, m) in models {
            row["methods"][name] = metrics(&m, &test, &sets, required);
            row["methods"][name]["change"] = json!(m.change(&base));
        }
        out[(stage + 1).to_string()] = row;
    }
    out
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn no_shared_templates() {
        for seed in [34801, 34901] {
            let mut seen = HashSet::new();
            for offset in 0..6 {
                let templates: HashSet<_> =
                    (0..108).map(|j| geometry(seed, offset * 1000, j)).collect();
                assert!(templates.is_disjoint(&seen));
                seen.extend(templates);
            }
            assert_eq!(seen.len(), 108);
        }
    }
    #[test]
    fn pixels_determine_features() {
        let mut imgs = Images {
            seed: 55,
            grouped: true,
            stress: true,
            seen: HashSet::new(),
        };
        let batch = imgs.batch(0, 128, 0);
        for item in batch {
            assert_eq!(item.x[0] > 0., item.y);
            assert_eq!(item.aux, item.y)
        }
    }
}
