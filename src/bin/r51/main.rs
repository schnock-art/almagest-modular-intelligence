//! R51/1. Trusted internal worker. Run in a new private directory.
mod restore;
use ami::shortcut::{Op::*, execute};
use petgraph::{algo::dijkstra, graph::DiGraph};
use serde::Deserialize;
use serde_json::{Value, json};
use std::{
    fs::File,
    io::{self, BufRead, Read, Seek, SeekFrom, Write},
    time::Instant,
};

#[derive(Deserialize)]
struct Q {
    kind: String,
    arm: String,
    seed: usize,
    n: usize,
    cap: usize,
    cold: usize,
}
fn ns(t: Instant) -> u64 {
    t.elapsed().as_nanos() as u64
}
fn distance(seed: usize, w: usize) -> u8 {
    if w == 0 {
        return (seed % 181) as u8;
    }
    let mut g = DiGraph::<(), usize>::new();
    let v: Vec<_> = (0..w).map(|_| g.add_node(())).collect();
    for i in 0..w {
        for j in [1, 3, 7] {
            if i + j < w {
                g.add_edge(v[i], v[i + j], weight(seed, i, j));
            }
        }
    }
    (dijkstra(&g, v[0], Some(v[w - 1]), |e| *e.weight())[&v[w - 1]] % 181) as u8
}
fn weight(s: usize, i: usize, j: usize) -> usize {
    1 + (s * (i + 1) + 13 * j + i * i) % 37
}
fn verify(s: usize, w: usize) -> u8 {
    if w == 0 {
        return (s % 181) as u8;
    }
    let mut d = vec![usize::MAX; w];
    d[0] = 0;
    for i in 1..w {
        d[i] = [1, 3, 7]
            .into_iter()
            .filter(|&j| j <= i)
            .map(|j| d[i - j] + weight(s, i - j, j))
            .min()
            .unwrap()
    }
    (d[w - 1] % 181) as u8
}
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
struct Key {
    id: usize,
    rev: usize,
    w: usize,
}
impl Key {
    fn source(self, s: usize) -> usize {
        s + 19 * self.id + self.rev
    }
}
fn job(q: &Q, i: usize) -> Key {
    let j = i + q.seed;
    let (id, rev) = match q.kind.as_str() {
        "shift" => ((i / 100 % 3) * 4 + j % 4, i / 75),
        "mixed" | "hetero" => {
            let id = if i.is_multiple_of(13) {
                100 + i
            } else if i % 47 == 1 {
                9
            } else if i.is_multiple_of(5) {
                j % 8
            } else {
                j % 3
            };
            (id, if q.kind == "mixed" { 0 } else { i / 125 })
        }
        "season" | "cheap" => (i / 10 % 12, 0),
        "stable" => (0, 0),
        "drift" => ((i / 25 + j % 4) % 12, i / 150),
        _ => panic!("unknown stream"),
    };
    let w = match q.kind.as_str() {
        "cheap" => 0,
        "mixed" | "hetero" if id == 0 || id >= 100 => 0,
        "mixed" | "shift" => 32 + (q.seed + 11 * id) % 48,
        "hetero" if rev % 2 == 1 && id % 2 == 1 => 0,
        _ => 384 + (q.seed + id * 11) % 192,
    };
    Key { id, rev, w }
}
#[derive(Clone, Copy)]
struct Hot {
    key: Key,
    seen: usize,
    last: usize,
    table: [u8; 181],
}
impl Hot {
    fn new(key: Key, k: u8, i: usize) -> Self {
        let table = std::array::from_fn(|x| execute(&[M, A(k)], x as u16).unwrap());
        Self {
            key,
            seen: 1,
            last: i,
            table,
        }
    }
    fn score(&self, a: &str, i: usize, rev: usize) -> usize {
        let price = 1 + self.key.w;
        match a {
            "lru" | "vlru" | "fixed" | "archive" | "compact" | "adaptive" => self.last,
            "selective" => price * self.seen.min(8) / (1 + (i - self.last) / 8),
            "suspend" if self.key.rev != rev => 0,
            "demote" if self.key.rev != rev => 1,
            "reset" => price,
            _ => price * self.seen,
        }
    }
}
type Packed = [u8; 24];
fn pack(s: usize, e: &Hot) -> Packed {
    let mut p = [0; 24];
    for (b, v) in p.as_chunks_mut::<4>().0.iter_mut().zip([
        s,
        e.key.id,
        e.key.rev,
        e.key.w,
        e.table[180] as usize,
        1,
    ]) {
        b.copy_from_slice(&(v as u32).to_le_bytes())
    }
    p
}
fn decode(p: Packed) -> [usize; 6] {
    std::array::from_fn(|i| u32::from_le_bytes(p[4 * i..4 * i + 4].try_into().unwrap()) as usize)
}
fn run(q: &Q) -> Value {
    let a = q.arm.as_str();
    let cap = if a == "all" { q.n } else { q.cap };
    let disk = matches!(a, "archive" | "fixed" | "adaptive");
    let cool = matches!(a, "compact" | "fixed" | "adaptive");
    let start = Instant::now();
    let mut hot: Vec<Hot> = Vec::with_capacity(cap);
    let mut cold = if disk {
        Some(
            File::options()
                .create_new(true)
                .read(true)
                .write(true)
                .open(format!("{a}.bin"))
                .unwrap(),
        )
    } else {
        None
    };
    let mut index = [false; 64];
    let mut compact = [None::<Packed>; 4];
    let mut hist = [0usize; 16];
    let mut clock = [0u64; 13];
    let mut trace = Vec::with_capacity(q.n);
    let mut transferred = [0usize; 2];
    let mut extent = 0;
    let mut peak = 0;
    let mut live = 0;
    let mut churn = 0;
    let mut prev = 0;
    for i in 0..q.n {
        let t0 = Instant::now();
        let key = job(q, i);
        let t = Instant::now();
        churn += usize::from(key.rev != prev);
        prev = key.rev;
        if matches!(a, "valid" | "vlru" | "fixed" | "adaptive") {
            hot.retain(|e| e.key.rev == key.rev)
        }
        if a == "scan" {
            std::hint::black_box(hot.iter().filter(|e| e.key.rev != key.rev).count());
        }
        let stale = hot.iter().filter(|e| e.key.rev != key.rev).count();
        let mismatch = hot
            .iter()
            .any(|e| e.key.id == key.id && e.key.rev != key.rev);
        clock[0] += ns(t);
        let t = Instant::now();
        let hit = hot.iter().position(|e| e.key == key);
        clock[1] += ns(t);
        let t = Instant::now();
        let count = &mut hist[key.id % 16];
        *count += 1;
        let keep = match a {
            "resident" => false,
            "selective" => key.w > 0 && (key.rev == 0 || *count >= 2),
            "adaptive" => key.w > 0 && (*count >= 2 || key.w >= 384),
            _ => true,
        };
        let slot = key.id % q.cold;
        let mut route = 0;
        let mut invalid = 0;
        clock[2] += ns(t);
        let entry = if let Some(k) = hit {
            let mut e = hot[k];
            e.seen += 1;
            e.last = i;
            route = 1;
            e
        } else {
            let t = Instant::now();
            let mut raw = if cool { compact[key.id % 4] } else { None };
            let mut level = 2;
            if raw.is_some_and(|p| decode(p)[1] != key.id) {
                raw = None
            }
            let fetch = raw.is_none() && disk && index[slot];
            clock[3] += ns(t);
            if fetch {
                let t = Instant::now();
                let f = cold.as_mut().unwrap();
                let mut p = [0; 24];
                f.seek(SeekFrom::Start((slot * 24) as u64)).unwrap();
                f.read_exact(&mut p).unwrap();
                transferred[0] += 24;
                raw = Some(p);
                level = 3;
                clock[4] += ns(t);
            }
            let mut restored = None;
            if let Some(p) = raw {
                let t = Instant::now();
                let [s, id, r, w, k, v] = decode(p);
                clock[5] += ns(t);
                let t = Instant::now();
                if (s, id, r, w, v) == (q.seed, key.id, key.rev, key.w, 1)
                    && k == verify(key.source(s), w) as usize
                {
                    restored = Some(k as u8);
                    route = level
                } else {
                    invalid = 1
                }
                clock[6] += ns(t);
            }
            let t = Instant::now();
            let k = restored.unwrap_or_else(|| distance(key.source(q.seed), key.w));
            clock[7] += ns(t);
            let t = Instant::now();
            let e = Hot::new(key, k, i);
            clock[8] += ns(t);
            e
        };
        let mut victim = -1i64;
        let t = Instant::now();
        let mut admit = keep;
        let mut evicted = None;
        if keep && hit.is_none() && hot.len() == cap {
            let k = (0..cap)
                .min_by_key(|&k| (hot[k].score(a, i, key.rev), hot[k].last))
                .unwrap();
            if a == "selective" && hot[k].score(a, i, key.rev) > entry.score(a, i, key.rev) {
                admit = false
            } else {
                victim = k as i64;
                evicted = Some(hot.swap_remove(k))
            }
        }
        clock[9] += ns(t);
        if let Some(old) = evicted {
            let t = Instant::now();
            let write =
                disk && (a != "adaptive" || (old.key.w >= 384 && old.seen > 1 && churn * 50 < i));
            clock[2] += ns(t);
            if cool || write {
                let t = Instant::now();
                let p = pack(q.seed, &old);
                clock[10] += ns(t);
                if cool {
                    let t = Instant::now();
                    compact[old.key.id % 4] = Some(p);
                    clock[3] += ns(t)
                }
                if write {
                    let t = Instant::now();
                    let pos = old.key.id % q.cold;
                    let f = cold.as_mut().unwrap();
                    f.seek(SeekFrom::Start((pos * 24) as u64)).unwrap();
                    f.write_all(&p).unwrap();
                    transferred[1] += 24;
                    extent = extent.max(24 * (pos + 1));
                    clock[11] += ns(t);
                    let t = Instant::now();
                    index[pos] = true;
                    clock[3] += ns(t)
                }
            }
        }
        let t = Instant::now();
        if admit {
            if let Some(k) = hit {
                hot[k] = entry
            } else {
                hot.push(entry)
            }
        }
        peak = peak.max(hot.len());
        live += hot.len();
        let x = if matches!(q.kind.as_str(), "mixed" | "shift") {
            (q.seed + i) * 71 % 180
        } else {
            (q.seed + i * 71) % 181
        };
        let y = entry.table[x];
        clock[12] += ns(t);
        trace.push([
            y as i64,
            route,
            stale as i64,
            mismatch as i64,
            victim,
            admit as i64,
            invalid,
            ns(t0) as i64,
        ]);
    }
    if let Some(f) = cold {
        f.sync_data().unwrap()
    }
    let wall = ns(start);
    let metadata = size_of_val(&hot)
        + size_of_val(&compact)
        + size_of_val(&hist)
        + size_of_val(&index)
        + size_of::<Option<File>>()
        + 2 * size_of::<usize>();
    json!({"wall":wall,"trace":trace,"stages":clock,"transfer":transferred,"extent":extent,"live":live,"peak":peak,"metadata":metadata,"slot":size_of::<Hot>(),"allocated":metadata+hot.capacity()*size_of::<Hot>(),"churn":churn})
}
fn main() {
    for line in io::stdin().lock().lines() {
        let q: Q = serde_json::from_str(&line.unwrap()).unwrap();
        assert!(
            (1..=10000).contains(&q.n)
                && (1..=64).contains(&q.cold)
                && (1..=16).contains(&q.cap)
                && q.seed < 10000000
        );
        println!(
            "{}",
            match q.kind.as_str() {
                "restore" | "learn" | "experience" | "prepare" => restore::run(&q),
                _ => run(&q),
            }
        );
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn compact_and_expanded_agree() {
        for w in [0, 32, 79, 384, 575] {
            let key = Key { id: 9, rev: 5, w };
            let s = 64;
            let k = distance(key.source(s), w);
            assert_eq!(k, verify(key.source(s), w));
            let hot = Hot::new(key, k, 1);
            assert_eq!(decode(pack(s, &hot)), [s, 9, 5, w, k as usize, 1]);
            for (x, y) in hot.table.into_iter().enumerate() {
                assert_eq!(y as usize, (180 + k as usize - x) % 181);
            }
        }
    }
    #[test]
    fn release_obsolete_only() {
        let q = Q {
            kind: "shift".into(),
            arm: "valid".into(),
            n: 225,
            seed: 181,
            cap: 4,
            cold: 16,
        };
        let r = run(&q);
        assert_eq!(r["churn"], 2);
        assert!(r["trace"].as_array().unwrap().iter().all(|v| v[2] == 0));
        let control = run(&Q {
            arm: "cost".into(),
            ..q
        });
        assert!(
            control["trace"]
                .as_array()
                .unwrap()
                .iter()
                .any(|v| v[2] != 0)
        );
    }
}
