//! Post-registration diagnostic. No change to catalogue defaults.
use ami::a1::math::{Entry, Registry};
use std::{collections::HashMap, hint::black_box as opaque, time::Instant};
fn index(r: &Registry) -> HashMap<&str, &Entry> {
    r.entries().iter().map(|e| (e.id, e)).collect()
}
fn timed(n: usize, mut call: impl FnMut(usize)) -> f64 {
    for j in 0..256 {
        call(j)
    }
    let t = Instant::now();
    for j in 0..n {
        call(j)
    }
    t.elapsed().as_nanos() as f64 / n as f64
}
fn main() {
    assert!(!opaque(cfg!(debug_assertions)));
    println!("size,build_ns,linear_mixed,hash_mixed,linear_spread,hash_spread");
    for size in [22, 98] {
        let r = Registry::prefix(size);
        let first = ["above", "distance", "nonexistent"];
        let all: Vec<_> = r.entries().iter().map(|e| e.id).collect();
        for b in 0..12 {
            let h = index(&r);
            for k in first.iter().chain(all.iter()) {
                assert_eq!(r.find(k).map(|e| e.id), h.get(k).map(|e| e.id));
            }
            let mut t = [0.; 5];
            for i in 0..5 {
                let j = (i + b) % 5;
                t[j] = if j == 0 {
                    timed(10000, |_| {
                        opaque(index(opaque(&r)));
                    })
                } else {
                    let keys = if j < 3 { &first[..] } else { &all[..] };
                    if j % 2 == 1 {
                        timed(1000000, |i| {
                            opaque(r.find(opaque(keys[i % keys.len()])));
                        })
                    } else {
                        timed(1000000, |i| {
                            opaque(h.get(opaque(keys[i % keys.len()])));
                        })
                    }
                };
            }
            println!("{size},{},{},{},{},{}", t[0], t[1], t[2], t[3], t[4]);
        }
    }
}
