use super::*;
use petgraph::{algo::dijkstra, graph::DiGraph};

pub(super) fn distance(seed: usize, width: usize) -> u8 {
    let mut graph = DiGraph::<(), usize>::new();
    let v: Vec<_> = (0..width).map(|_| graph.add_node(())).collect();
    for i in 0..width {
        for step in [1, 3, 7] {
            if i + step < width {
                graph.add_edge(
                    v[i],
                    v[i + step],
                    1 + (seed * (i + 1) + step * 13 + i * i) % 37,
                );
            }
        }
    }
    (dijkstra(&graph, v[0], Some(v[width - 1]), |e| *e.weight())[&v[width - 1]] % 181) as u8
}
#[derive(Clone, Copy)]
struct Entry {
    id: usize,
    revision: usize,
    width: usize,
    seen: usize,
    last: usize,
    original: [Op; 6],
    compiled: Option<[Op; 2]>,
    memo: Option<(u16, u8)>,
}
fn job(q: &Query, i: usize) -> (usize, usize, usize, u16) {
    let j = i + q.seed;
    if q.kind == "school" {
        let (id, revision) = if i >= 96 {
            (j % 3, 0)
        } else {
            match q.arm.as_str() {
                "volatile" => (j % 3, 1 + i / 6),
                "diverse" | "equalize" => (100 + i, 0),
                "balanced" => (j % 6, 0),
                _ => (j % 3, 0),
            }
        };
        return (
            id,
            revision,
            32 + (q.seed + id * 11) % 48,
            (j * 71 % 180) as u16,
        );
    }
    let id = match q.kind.as_str() {
        "mixed" if i.is_multiple_of(13) => 100 + i,
        "mixed" if i % 47 == 1 => 9,
        "mixed" if i.is_multiple_of(5) => j % 8,
        "mixed" => j % 3,
        "shift" => (i / 100 % 3) * 4 + j % 4,
        "recurring" => j % 3,
        _ => 0,
    };
    let revision = if q.kind == "shift" { i / 75 } else { 0 };
    let width = if q.kind == "cheap" || (q.kind == "mixed" && (id == 0 || id >= 100)) {
        0
    } else {
        32 + (q.seed + id * 11) % 48
    };
    let x = if (q.kind == "rare" && i % 100 == 99) || (q.kind == "frequent" && i % 10 == 9) {
        180
    } else {
        (j * 71 % 180) as u16
    };
    (id, revision, width, x)
}
fn price(e: &Entry) -> usize {
    1 + e.width
}
fn score(e: &Entry, arm: &str, i: usize) -> usize {
    match arm {
        "lfu" => e.seen,
        "cost" => price(e) * e.seen,
        "selective" => price(e) * e.seen.min(8) / (1 + (i - e.last) / 8),
        _ => e.last,
    }
}
fn compile(e: &mut Entry, arm: &str, exception: bool) -> bool {
    let shift = shortcut::execute(&e.original, 180).unwrap();
    let candidate = [M, A(shift)];
    // The aggressive control drops the guard. The conservative route
    // attempts this rewrite first but rejects it on a boundary witness.
    let safe = shortcut::verify(&e.original, &candidate);
    let rejected =
        exception && arm == "validated" && shortcut::execute(&candidate, 180) != Some(180);
    if safe {
        e.compiled = Some(candidate)
    }
    rejected
}
pub(super) fn run(q: &Query) -> Value {
    let start = Instant::now();
    let a = q.arm.as_str();
    let cap = if a == "all" { q.n } else { q.cap };
    let mut slots: Vec<Entry> = Vec::with_capacity(cap);
    let mut answers = Vec::with_capacity(q.n);
    let mut routes = Vec::with_capacity(q.n);
    let mut stages = [0u64; 8];
    let mut evicted = Vec::new();
    let mut hits = 0;
    let mut rejects = 0;
    let mut peak = 0;
    let mut reg = Registry::default();
    let mut history = [0usize; 16];
    let exception = matches!(q.kind.as_str(), "rare" | "frequent");
    let school = q.kind == "school";
    let mut prefix = 0;
    let mut before = Vec::new();
    let mut learned = 0;
    let mut existing = 0;

    let mut begin = start;
    let mut prefix_hits = 0;
    let mut prefix_learned = 0;
    let mut prefix_stages = stages;
    for i in 0..q.n {
        if school && i < 96 && a == "none" {
            continue;
        }
        if school && i == 96 {
            if matches!(a, "remove" | "equalize") {
                slots.clear();
                history.fill(0);
            }
            if a == "transplant" {
                let donor = slots.clone();
                slots.clear();
                history.fill(0);
                slots.extend_from_slice(&donor);
            }
            before = slots
                .iter()
                .map(|e| (e.id, e.revision, e.compiled))
                .collect();
            prefix = ns(start);
            prefix_hits = hits;
            prefix_learned = learned;
            prefix_stages = stages;
            begin = Instant::now();
        }
        let (id, revision, width, x) = job(q, i);
        let t = Instant::now();
        let pos = slots
            .iter()
            .position(|e| e.id == id && e.revision == revision);
        stages[0] += ns(t);
        let t = Instant::now();
        let mut e = if let Some(k) = pos {
            hits += 1;
            slots[k]
        } else {
            let seed = q.seed + id * 19 + revision;
            let k = if width == 0 {
                (seed % 181) as u8
            } else {
                distance(seed, width)
            };
            let mut original = [U, D, F, M, A(k), R];
            if school {
                let samples = [0u16, 11, 87].map(|x| (x, ((180 - x + k as u16) % 181) as u8));
                let path = discover("auto", &samples, &[]).unwrap();
                assert!(shortcut::verify(&path, &[M, A(k)]));
                if path.len() == 1 {
                    original[3] = path[0];
                    original[4] = I;
                    if i >= 96 {
                        existing += 1;
                    }
                } else {
                    original[3..5].copy_from_slice(&path);
                }
                learned += 1;
            }
            Entry {
                id,
                revision,
                width,
                last: i,
                seen: 0,
                original,
                compiled: None,
                memo: None,
            }
        };
        stages[1] += ns(t);
        let t = Instant::now();
        e.last = i;
        e.seen += 1;
        let count = &mut history[id % 16];
        *count += 1;
        let keep = match a {
            "resident" | "direct" => false,
            "threshold" | "priced" => width >= 48,
            "history" => *count >= 3,
            "adaptive" | "selective" => width > 0 && (revision == 0 || *count >= 2),
            _ => true,
        };
        let attempt = if school {
            e.seen == 3
        } else {
            match a {
                "validated" | "aggressive" => e.seen == 3,
                "compiled" => e.seen == 1,
                "adaptive" => e.seen == 16,
                _ => false,
            }
        };
        stages[2] += ns(t);
        let t = Instant::now();
        if attempt {
            rejects += usize::from(compile(&mut e, a, exception))
        }
        stages[3] += ns(t);
        let t = Instant::now();
        let (mut y, route) = match (a, e.memo, e.compiled) {
            ("memo", Some((key, v)), _) if key == x => (v, 1),
            ("wrapper", _, _) => (legacy(&mut reg, id, &e.original, i, x).unwrap(), 2),
            ("cse", _, _) => (shortcut::execute(&e.original, x).unwrap(), 3),
            (_, _, Some(p)) => (shortcut::execute(&p, x).unwrap(), 4),
            _ => (shortcut::execute(&e.original, x).unwrap(), 0),
        };
        // Two consumers of the original bearing (placement and monitoring).
        // CSE and compiled routes share a single evaluated result.
        if route == 0 {
            assert_eq!(
                shortcut::execute(std::hint::black_box(&e.original), x),
                Some(y)
            );
        }
        stages[4] += ns(t);
        let t = Instant::now();
        if exception && x == 180 && !(a == "aggressive" && e.compiled.is_some()) {
            y = 180
        }
        if a == "memo" {
            e.memo = Some((x, y))
        }
        answers.push(y);
        routes.push(route);
        stages[5] += ns(t);
        let t = Instant::now();
        let mut admit = keep;
        if keep && pos.is_none() && slots.len() == cap {
            let k = (0..cap)
                .min_by_key(|&k| (score(&slots[k], a, i), slots[k].last))
                .unwrap();
            if a == "selective" && score(&slots[k], a, i) > score(&e, a, i) {
                admit = false
            } else {
                evicted.push((i, slots[k].id, slots[k].revision));
                slots.swap_remove(k);
            }
        }
        stages[6] += ns(t);
        let t = Instant::now();
        if admit {
            if let Some(k) = pos {
                slots[k] = e
            } else {
                slots.push(e)
            }
        }
        peak = peak.max(slots.len());
        stages[7] += ns(t);
    }
    let bytes = slots.capacity() * size_of::<Entry>()
        + size_of_val(&slots)
        + size_of_val(&history)
        + reg.storage();
    let wall = ns(begin);
    json!({"prefix":prefix,"prefix_hits":prefix_hits,"prefix_stages":prefix_stages,"before":before,"existing":existing,"learned":learned-prefix_learned-existing,"wall":wall,"answers":answers,"routes":routes,"stages":stages,"evicted":evicted,"hits":hits,"peak":peak,"bytes":bytes,"rejects":rejects,"state":slots.iter().map(|e|(e.id,e.revision,e.original,e.compiled)).collect::<Vec<_>>()})
}

#[test]
fn history_can_find_a_primitive() {
    let r = run(&Query {
        arm: "none".into(),
        kind: "school".into(),
        seed: 181,
        n: 196,
        cap: 4,
    });
    assert_eq!(r["answers"].as_array().unwrap().len(), 100);
}
