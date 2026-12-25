use crate::world::draw;
use ami::{
    consolidation::{Step::*, *},
    m32::{Domain, Request, Task},
    shortcut::{Op::*, *},
};
use serde_json::{Value, json};
use std::{hint::black_box, time::Instant};
fn primitive(p: &[Op]) -> Vec<Step> {
    p.iter().copied().map(Primitive).collect()
}
pub fn identity(seed: u64) -> Value {
    let mut counts = [[0usize; 4]; 4];
    let mut example = None;
    for i in 0..32 {
        let k = 1 + (draw(seed, i, 0) % 80) as u8;
        let mut r = Registry::default();
        let c = Contract::default();
        let id = r.register(c, primitive(&[A(k)]), false).unwrap();
        for j in 0..8 {
            let mut t = c;
            let mut p = vec![A(k)];
            match j {
                1 => p.insert(0, I),
                2 => p[0] = A(k + 1),
                3 => t.ecliptic = false,
                4 => t.margin = 3,
                5 => t.upper = 89,
                6 => t.abstain_invalid = true,
                7 => t.tap = Some(1),
                _ => (),
            }
            let other = r.register(t, primitive(&p), false).unwrap();
            let a = r.inspect(id).unwrap();
            let b = r.inspect(other).unwrap();
            let truth = t == c
                && (0..181)
                    .all(|x| execute(&p, x) == Some(((x as i32 + k as i32).rem_euclid(181)) as u8));
            let sample = (0..4).all(|x| execute(&p, x) == execute(&a.original, x));
            let task = (0..181).all(|x| {
                decision(execute(&p, x).unwrap(), 90, t.margin)
                    == decision(execute(&a.original, x).unwrap(), 90, c.margin)
            });
            for (row, pred) in
                counts
                    .iter_mut()
                    .zip([a.original == p, sample, task, a.interchangeable(b)])
            {
                row[match (truth, pred) {
                    (true, true) => 0,
                    (false, true) => 1,
                    (true, false) => 2,
                    _ => 3,
                }] += 1;
            }
            if i == 0 {
                example = Some(a.clone())
            }
        }
    }
    json!({"matrix":counts,"example":example})
}
fn stream(seed: u64, i: usize, change: bool) -> Path {
    let k = 1 + (draw(seed, i, 0) % 16) as u8;
    let x = if change {
        vec![A(19), R, R]
    } else {
        vec![R, F, A(7)]
    };
    let z = vec![I, I];
    let blocks = [
        x,
        vec![M, M, A(9)],
        z.clone(),
        vec![R, A(k)],
        if change { z } else { vec![F, F, F] },
    ];
    let mut p = vec![];
    if i % 2 == 1 {
        p.push(I)
    }
    let order = match draw(seed, i, 1) % 8 {
        0 if i >= 256 => "013",
        0 => "01",
        1 => "02",
        2 => "10",
        3 => "20",
        4 => "23",
        5 => "30",
        6 => "22",
        _ => "43",
    };
    for j in order.bytes() {
        p.extend(&blocks[(j - b'0') as usize])
    }
    p
}
fn census(paths: &[Path]) -> Vec<(Path, usize)> {
    let mut v: Vec<(Path, usize)> = vec![];
    for p in paths {
        let mut unique = vec![];
        for n in 2..=4 {
            for w in p.windows(n) {
                if unique.contains(&w) {
                    continue;
                }
                unique.push(w);
                if let Some(row) = v.iter_mut().find(|(path, _)| path == w) {
                    row.1 += 1
                } else if v.len() < 1024 {
                    v.push((w.to_vec(), 1))
                }
            }
        }
    }
    v
}
pub fn mine(seed: u64) -> Value {
    let input: Vec<_> = (0..256).map(|i| stream(seed, i, false)).collect();
    let now = Instant::now();
    let hist = census(&input);
    let scan = now.elapsed().as_nanos() as u64;
    let mut rows = json!({});
    for mode in ["length", "frequency", "behavior", "shape", "cost"] {
        let now = Instant::now();
        let groups: Vec<Vec<u8>> = hist
            .iter()
            .map(|(p, _)| match mode {
                "behavior" => (0..181).map(|x| execute(p, x).unwrap()).collect(),
                "shape" => serde_json::to_vec(
                    &p.iter()
                        .map(|&o| if matches!(o, A(_)) { A(0) } else { o })
                        .collect::<Vec<_>>(),
                )
                .unwrap(),
                _ => vec![],
            })
            .collect();
        let mut order: Vec<_> = (0..hist.len()).collect();
        order.sort_by_cached_key(|&i| {
            let (p, n) = &hist[i];
            let score = match mode {
                "length" => p.len(),
                "frequency" => *n,
                "cost" => n * (ticks(p) as usize - 2),
                _ => hist
                    .iter()
                    .enumerate()
                    .filter(|(j, _)| groups[*j] == groups[i])
                    .map(|(_, (_, c))| c)
                    .sum(),
            };
            std::cmp::Reverse(score)
        });
        let ns = now.elapsed().as_nanos() as u64;
        let bytes = groups.iter().map(Vec::capacity).sum::<usize>()
            + hist
                .iter()
                .map(|(p, _)| p.capacity() * size_of::<Op>() + size_of::<(Path, usize)>())
                .sum::<usize>();
        for changed in [false, true] {
            let test = census(
                &(256..512)
                    .map(|i| stream(seed, i, changed))
                    .collect::<Vec<_>>(),
            );
            let useful = |i: usize| {
                test.iter()
                    .any(|(p, n)| *p == hist[i].0 && n * (ticks(p) as usize - 2) >= 1000)
            };
            let hit = order.iter().take(8).filter(|&&j| useful(j)).count();
            let relevant = order.iter().filter(|&&j| useful(j)).count();
            rows[if changed { "shift" } else { "stable" }][mode] =
                json!({"hit":hit,"relevant":relevant,"ns":ns,"bytes":bytes});
        }
    }
    json!({"cells":rows,"scan_ns":scan,"windows":hist.len()})
}
pub fn encapsulate(seed: u64) -> Value {
    let t = Task {
        threshold: 90,
        domain: Domain::A,
        request: Request::Both,
        mandatory: false,
        fallback: false,
        budget: None,
        max_error: None,
    };
    let mut timing = [[0u64; 2]; 2];
    let mut errors = 0;
    let mut rejected = 0;
    for i in 0..16 {
        let mut r = Registry::default();
        let c = Contract::default();
        let k = 1 + (draw(seed, i, 0) % 80) as u8;
        let rot = r.register(c, vec![Primitive(A(k))], false).unwrap();
        let b = r.register(c, vec![Primitive(R), Call(rot)], false).unwrap();
        let pair = r
            .register(c, vec![Call(b), Primitive(M), Call(b)], false)
            .unwrap();
        let h = r
            .register(c, vec![Call(pair), Primitive(I), Call(pair)], false)
            .unwrap();
        let flat = r.inspect(h).unwrap().original.clone();
        let ids: Vec<_> = flat
            .iter()
            .map(|&op| r.register(c, vec![Primitive(op)], false).unwrap())
            .collect();
        let direct = r.register(c, primitive(&flat), false).unwrap();
        for x in (0..=181).chain([65535]) {
            errors += usize::from(r.call(h, x) != r.call(direct, x))
        }
        for (j, handles) in [ids.as_slice(), &[h]].into_iter().enumerate() {
            let now = Instant::now();
            for _ in 0..256 {
                for &id in handles {
                    assert_eq!(black_box(r.plan(t, &[id]).unwrap().selected), Some(0))
                }
            }
            timing[j][0] += now.elapsed().as_nanos() as u64;
            let now = Instant::now();
            for x in 0..256 {
                let mut v = x % 181;
                for &id in handles {
                    v = r.call(id, v).unwrap().value as u16
                }
                black_box(v);
            }
            timing[j][1] += now.elapsed().as_nanos() as u64;
        }
        let bad = r
            .register(
                Contract {
                    ecliptic: false,
                    ..c
                },
                vec![Primitive(I)],
                false,
            )
            .unwrap();
        let abstain = r
            .register(
                Contract {
                    abstain_invalid: true,
                    ..c
                },
                vec![Primitive(I)],
                false,
            )
            .unwrap();
        rejected += usize::from(r.plan(t, &[bad]).unwrap().selected.is_none());
        rejected += usize::from(r.call(abstain, 181) == Err(Failure::Abstain));
        rejected +=
            usize::from(r.register(c, vec![Call(pair), Primitive(I), Call(pair)], false) == Ok(h));
        rejected += usize::from(
            r.register(
                c,
                vec![Call(Handle {
                    index: 63,
                    revision: 1,
                })],
                false,
            )
            .is_err(),
        );
        r.replace(rot, A(k + 1)).unwrap();
        rejected += usize::from(r.call(h, 0) == Err(Failure::Stale));
    }
    json!({"errors":errors,"checks":rejected,"timing_ns":timing,"calls":[11,1]})
}
pub fn simplify(seed: u64) -> Value {
    let mut costs = [0; 5];
    let mut lost = 0;
    let mut errors = 0;
    let mut flips = 0;
    let mut worst = 0;
    let mut cache = std::collections::HashMap::new();
    for i in 0..32 {
        let k = 1 + (draw(seed, i, 0) % 80) as u8;
        let (p, add) = if i % 2 == 0 {
            (vec![R, F, A(k), A(3), M, M], k + 3)
        } else {
            (vec![U, D, I, A(k), M, M], k)
        };
        let best = cache
            .entry(p.clone())
            .or_insert_with(|| propose(&p, true).best().path.clone());
        let tap = i % 3 == 0;
        let segmented = if tap {
            propose(&p[2..], true).best().path.clone()
        } else {
            best.clone()
        };
        let mut reg = Registry::default();
        let h = reg
            .register(Contract::default(), primitive(&p), false)
            .unwrap();
        lost += usize::from(tap && best.len() < 2);
        for (v, c) in costs.iter_mut().zip([
            ticks(&p),
            ticks(&p) + 1,
            ticks(best),
            ticks(&segmented) + u32::from(tap),
            4,
        ]) {
            *v += c
        }
        for x in (0..=181u16).chain([65535]) {
            let raw = execute(&p, x);
            let mid = if tap {
                execute(&propose(&p[..2], true).best().path, x)
            } else {
                Some(x as u8)
            };
            if tap {
                errors += usize::from(mid != execute(&p[..2], x))
            }
            let end = if tap {
                mid.and_then(|v| execute(&segmented, v.into()))
            } else {
                execute(&segmented, x)
            };
            let direct = (x <= 180).then(|| ((x + add as u16) % 181) as u8);
            for actual in [
                reg.call(h, x).ok().map(|v| v.value),
                execute(best, x),
                end,
                direct,
            ] {
                errors += usize::from(actual != raw)
            }
            if x <= 180 - add as u16 {
                errors += usize::from(raw != Some(x as u8 + add))
            }
            if let Some(v) = raw {
                let approx = execute(&p, x / 4 * 4).unwrap();
                worst = worst.max(v.abs_diff(approx));
                for threshold in [1, 90, 180] {
                    for margin in [0, 2, 40] {
                        flips += usize::from(
                            decision(v, threshold, margin) != decision(approx, threshold, margin),
                        )
                    }
                }
            }
        }
    }
    json!({"costs":costs,"lost":lost,"errors":errors,"flips":flips,"worst":worst,"duplicates":32-cache.len()})
}
