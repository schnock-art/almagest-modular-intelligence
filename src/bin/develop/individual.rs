use super::*;
fn top(values: impl Iterator<Item = usize>) -> Library {
    let mut counts = [0usize; 16];
    for k in values {
        counts[k] += 1;
    }
    let mut keys: Vec<_> = (1..16).collect();
    keys.sort_by_key(|&k| std::cmp::Reverse(counts[k]));
    keys.truncate(4);
    keys
}
pub fn structure(seed: u64) -> Value {
    let history: Vec<_> = (0..64)
        .flat_map(|i| [1 + draw(seed, i, 0) % 6, 1 + draw(seed, i, 1) % 6])
        .collect();
    let graphs: Vec<Vec<Library>> = (0..192)
        .map(|i| {
            let key = |j| {
                if i % 2 == 0 {
                    1 + draw(seed, 100 + i, j) % 6
                } else {
                    4 + draw(seed, 100 + i, j) % 8
                }
            };
            let mut g = vec![vec![key(1)]];
            for b in 0..2 + draw(seed, i, 3) % 3 {
                g.push(
                    (0..1 + draw(seed, i, 4 + b) % 3)
                        .map(|j| key(2 + 3 * b + j))
                        .collect(),
                );
            }
            g
        })
        .collect();
    let mut out = json!({});
    for arm in [
        "flat",
        "manual",
        "random",
        "frequency",
        "hierarchy",
        "compiler",
        "path",
        "memo",
        "oracle",
    ] {
        let start = Instant::now();
        let lib = match arm {
            "manual" => vec![1, 2, 3, 4],
            "random" => {
                let mut v: Vec<_> = (1..=6).collect();
                v.sort_by_key(|&k| draw(seed, k, 19));
                v.truncate(4);
                v
            }
            "frequency" | "hierarchy" => top(history.iter().copied()),
            "oracle" => top(graphs.iter().flatten().flatten().copied()),
            _ => vec![],
        };
        let mut loss = lib.len() * 24
            + match arm {
                "frequency" | "hierarchy" => 128,
                "oracle" => graphs.iter().flatten().map(Vec::len).sum(),
                _ => 0,
            };
        let mut tight = 0usize;
        let mut cache = Vec::new();
        let (mut nodes, mut ops, mut feasible, mut hits, mut costs) = (0, 0, 0, [0; 2], [0; 2]);
        for (i, g) in graphs.iter().enumerate() {
            let before = (nodes, ops, loss);
            let mut root = draw(seed, i, 20) % 181;
            for (b, path) in g.iter().enumerate() {
                let mut x = root;
                let mut j = 0;
                while j < path.len() {
                    let k = path[j];
                    let pair = arm == "hierarchy"
                        && j + 1 < path.len()
                        && lib.contains(&k)
                        && lib.contains(&path[j + 1]);
                    let fast = lib.contains(&k) || matches!(arm, "compiler" | "path");
                    let memo = cache.iter().find(|&&(a, y, _)| a == k && y == x).copied();
                    let n = if arm == "path" {
                        path.len()
                    } else if pair {
                        2
                    } else {
                        1
                    };
                    let expected = path[j..j + n].iter().fold(x, |v, &a| apply(a, v, false));
                    nodes += if fast || memo.is_some() { 1 } else { 3 };
                    if let Some((_, _, y)) = memo {
                        x = y;
                        hits[i % 2] += 1;
                    } else {
                        let a = path[j..j + n].iter().sum::<usize>() % 181;
                        let y = apply(a, x, fast);
                        if arm == "memo" {
                            if cache.len() == 4 {
                                cache.remove(0);
                                loss += 1;
                            }
                            cache.push((k, x, y));
                            loss += 1;
                        }
                        loss += if fast { 4 } else { 60 };
                        if matches!(arm, "compiler" | "path") || pair {
                            loss += 24;
                        }
                        if fast {
                            hits[i % 2] += n;
                        }
                        ops += if fast { 1 } else { 3 };
                        x = y;
                    }
                    assert_eq!(x, expected);
                    j += n;
                }
                if b == 0 {
                    root = x;
                }
            }
            loss += nodes - before.0;
            costs[i % 2] += loss - before.2;
            tight += usize::from(nodes - before.0 <= 24 && ops - before.1 <= 12);
            feasible += usize::from(nodes - before.0 <= 24 && ops - before.1 <= 96);
        }
        out[arm] = json!({"loss":loss,"nodes":nodes,"ops":ops,"tight":tight,"bounded":feasible,"hits":hits,"costs":costs,"library":lib,"ns":start.elapsed().as_nanos() as u64});
    }
    out
}

pub fn monitor(seed: u64, jitter: bool) -> Value {
    let mut out = json!({});
    for arm in ["full", "eight", "sparse", "risk", "event"] {
        let mut episodes = [(45, 3), (126, 12), (213, 1), (307, 24), (411, 6)];
        if jitter {
            for (j, (start, _)) in episodes.iter_mut().enumerate() {
                *start = 96 * j + draw(seed, j, 33) % 72;
            }
        }
        let mut delays = episodes.map(|(_, len)| len);
        let (mut errors, mut until, mut checks, mut trace, mut visits, mut builds, mut moves) =
            (0, 0, 0, 0, 0, 0, 0);
        let mut book = Vec::new();
        let mut log = Vec::new();
        for i in 0..512 {
            let k = 1 + i / 128;
            let dirty = i % 96 == 0;
            visits += if arm == "full" {
                book.len()
            } else {
                usize::from(dirty)
            };
            if dirty {
                book.retain(|&v| v != k);
            }
            let event = !book.contains(&k);
            builds += insert(&mut book, k, 4, false);
            let x = draw(seed, i, 0) % 181;
            let fault = episodes.iter().position(|&(a, d)| i >= a && i < a + d);
            let mut y = (apply(k, x, true) + usize::from(fault.is_some())) % 181;
            let check = match arm {
                "full" => true,
                "eight" => i % 8 == 0,
                "sparse" => i % 32 == 0,
                "risk" => i % 16 == 0 || i < until,
                _ => event,
            };
            if check || event {
                if log.len() == log.capacity() {
                    moves += log.len();
                }
                log.push((k, x));
                trace += 1;
            }
            if check {
                checks += 1;
                let reference = apply(k, x, false);
                if reference != y {
                    let f = fault.unwrap();
                    delays[f] = delays[f].min(i - episodes[f].0);
                    until = i + 17;
                    y = reference;
                }
            }
            errors += usize::from(y != (x + k) % 181);
        }
        let missed = delays
            .iter()
            .zip(episodes)
            .filter(|(a, (_, d))| **a == *d)
            .count();
        out[arm] = json!({"loss":512*5+visits+trace+builds+60*checks+200*errors,"errors":errors,"trace":trace,"visits":visits,"moves":moves,"build":builds,"checks":checks,"missed":missed,"delay":delays});
    }
    out
}

pub fn control(seed: u64, jitter: bool) -> Value {
    let mut out = json!({});
    for arm in [
        "always",
        "never",
        "periodic",
        "event",
        "threshold",
        "experience",
        "adaptive",
        "layered",
        "oracle",
    ] {
        let mut cells = vec![];
        for dwell in [2, 16, 128] {
            let mut lib = vec![];
            let mut lengths = [0; 7];
            let (mut prev, mut streak, mut last, mut cost, mut built, mut hits) =
                (0, 0, 0, 0, 0, 0);
            for i in 0..512 {
                let k = 1 + if jitter {
                    draw(seed, i / dwell, 32) % 6
                } else {
                    (i / dwell) % 6
                };
                if k != prev {
                    lengths[prev] = streak;
                    last = streak;
                    prev = k;
                    streak = 0;
                }
                streak += 1;
                let experienced = lengths[k] >= 3;
                let want = match arm {
                    "always" => true,
                    "never" => false,
                    "periodic" => i % 8 == 0,
                    "event" => streak == 1,
                    "threshold" => streak == 3,
                    "experience" => experienced,
                    "adaptive" => streak == 3 || experienced,
                    "layered" => last >= 3 && (streak == 3 || experienced),
                    _ => dwell - i % dwell >= 3,
                };
                cost += 1 + match arm {
                    "never" => 0,
                    "adaptive" => 3,
                    "layered" => 5,
                    _ => 1,
                };
                if want && !lib.contains(&k) {
                    cost += 120 + insert(&mut lib, k, 2, false);
                    built += 1;
                }
                let fast = lib.contains(&k);
                hits += usize::from(fast);
                let x = draw(seed, i, 1) % 181;
                assert_eq!(apply(k, x, fast), (x + k) % 181);
                cost += if fast { 4 } else { 60 };
            }
            cells.push([cost, built, hits]);
        }
        out[arm] = json!({"loss":cells.iter().map(|c|c[0]).sum::<usize>(),"cells":cells});
    }
    out
}

pub fn repair(seed: u64) -> Value {
    let mut out = json!({});
    for arm in ["shared", "tapped", "private", "aware"] {
        let (mut loss, mut errors, mut located, mut prediction_errors) = (0, 0, 0, 0);
        let mut by_sign = [0; 2];
        for i in 0..64 {
            let a = 1 + (draw(seed, i, 0) % 4) as i32;
            let c = 1 + (draw(seed, i, 1) % 4) as i32;
            let b = (draw(seed, i, 2) % 8) as i32;
            let mode = if arm == "aware" {
                ["shared", "tapped", "private"]
                    .into_iter()
                    .min_by_key(|m| match *m {
                        "shared" => 32 + 6 + 8 * 200,
                        "tapped" => 48 + 10,
                        _ => 64 + 6,
                    })
                    .unwrap()
            } else {
                arm
            };
            let risk = mode == "shared";
            let hidden = draw(seed, i, 3).is_multiple_of(2);
            let sign = draw(seed, i, 4) % 2;
            let delta = [1, -2][sign];
            let h = |x| a * x + if hidden { delta } else { 0 };
            let primary = |x| h(x) + b + if hidden { 0 } else { delta };
            let residual = primary(1) - (a + b);
            let local = mode == "tapped" && h(1) != a;
            located += usize::from(mode == "tapped" && local == hidden);
            loss += match mode {
                "shared" => 38,
                "tapped" => 58,
                _ => 70,
            };
            let before = errors;
            for x in 1..=16 {
                let fixed = h(x) - if local { residual } else { 0 };
                let y = primary(x) - residual;
                let z = if mode == "private" {
                    c * a * x
                } else {
                    c * fixed
                };
                assert_eq!(y, a * x + b);
                errors += usize::from(z != c * a * x);
            }
            by_sign[sign] += errors - before;
            prediction_errors += usize::from(risk != (errors > before));
        }
        out[arm] = json!({"loss":loss+errors*200,"errors":errors,"located":located,"by_sign":by_sign,"forecast_misses":prediction_errors});
    }
    out
}
