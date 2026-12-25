use crate::world::draw;
use serde_json::{Value, json};
use std::{hint::black_box, time::Instant};

#[inline(never)]
fn energy(x: &[i32], depth: usize, odd: bool) -> i64 {
    let mut v = x.to_vec();
    for _ in 0..depth {
        if odd {
            v.rotate_left(1)
        }
        for p in v.as_chunks_mut::<2>().0 {
            let (a, b) = (p[0], p[1]);
            p[0] = a + b;
            p[1] = a - b;
        }
    }
    v.iter().map(|&y| i64::from(y) * i64::from(y)).sum()
}
fn ns(t: Instant) -> u64 {
    t.elapsed().as_nanos() as u64
}
fn med(mut a: [u64; 3]) -> u64 {
    a.sort();
    a[1]
}
pub fn run(seed: u64) -> Value {
    let mut rows = json!({});
    for n in [1, 64, 1024, 8192] {
        let inputs: Vec<Vec<_>> = (0..288)
            .map(|i| {
                (0..n)
                    .map(|k| (draw(seed, i * 128 + k / 64, k % 64) % 17) as i32 - 8)
                    .collect()
            })
            .collect();
        for (name, count, d, b, routes, bank, period) in [
            ("stable", 512, 2, 4, 1, 256, 512),
            ("short", 24, 1, 2, 4, 8, 24),
            ("dynamic", 256, 3, 3, 8, 256, 16),
            ("unique", 256, 2, 1, 4, 256, 256),
        ] {
            let key = format!("{name}/{n}");
            let mut base = vec![];
            let mut expected = vec![];
            for mode in [
                "original",
                "continuous",
                "periodic",
                "fixed",
                "event",
                "adaptive",
                "compiler",
                "manual",
                "oracle",
            ] {
                let mut times = [0; 3];
                let mut overhead = [0; 3];
                let mut check = [0; 3];
                let mut cumulative = vec![];
                let mut outputs = vec![];
                let mut predicted = 0.;
                let mut work = 0;
                let mut adopted = 0;
                let mut opportunities = 0;
                for pass in 0..4 {
                    let mut costs = vec![0; count];
                    outputs.clear();
                    outputs.reserve(count);
                    let mut active = [false; 8];
                    let mut seen = [0; 8];
                    let mut validation = 0;
                    let mut planning = 0;
                    work = 0;
                    adopted = 0;
                    opportunities = 0;
                    let start = Instant::now();
                    let mut enabled = true;
                    if mode == "adaptive" {
                        let now = Instant::now();
                        for x in &inputs[..32] {
                            black_box(energy(x, d, false));
                        }
                        let cal = ns(now);
                        work += 32;
                        planning += cal;
                        let c = cal as f64 / 32.;
                        let setup = (4 * (b + 1)) as f64 * c + 500.;
                        enabled = 16. * (b - 1) as f64 * c > setup;
                        predicted = if enabled {
                            ((period / routes - 2) * (b - 1)) as f64 * c - setup
                        } else {
                            0.
                        };
                    }
                    for (i, elapsed) in costs.iter_mut().enumerate() {
                        let j = i % routes;
                        let odd = (i / period) % 2 == 1;
                        let x = &inputs[32 + i % bank];
                        let f = || energy(black_box(x), d, odd);
                        let full = || (0..b).map(|_| f()).sum::<i64>();
                        let one = || f() * b as i64;
                        if i % period == 0 {
                            active.fill(false);
                            seen.fill(0);
                            opportunities += routes * usize::from(b > 1);
                        }
                        let visit = i % period / routes;
                        let sample = match mode {
                            "continuous" => true,
                            "periodic" => i % 32 < 4,
                            "fixed" => visit % 4 == 0,
                            "event" => visit < 2,
                            "adaptive" => enabled && visit < 2,
                            "compiler" => visit == 0,
                            _ => false,
                        };
                        if sample {
                            let now = Instant::now();
                            let ids = black_box([(j, d, odd); 4]);
                            seen[j] += 1;
                            let shared = b > 1 && ids[..b].iter().all(|id| *id == ids[0]);
                            planning += ns(now);
                            if shared && !active[j] && (seen[j] >= 2 || mode == "compiler") {
                                let now = Instant::now();
                                for _ in 0..if mode == "compiler" { 1 } else { 4 } {
                                    assert_eq!(full(), one());
                                    work += b + 1
                                }
                                validation += ns(now);
                                active[j] = true;
                                adopted += 1;
                            }
                        }
                        let shared = active[j] || matches!(mode, "manual" | "oracle");
                        work += if shared { 1 } else { b };
                        outputs.push(black_box(if shared { one() } else { full() }));
                        *elapsed = ns(start);
                    }
                    if pass > 0 {
                        times[pass - 1] = ns(start);
                        overhead[pass - 1] = planning;
                        check[pass - 1] = validation;
                        cumulative.push(costs)
                    }
                    if mode == "original" && pass == 0 {
                        expected = outputs.clone()
                    }
                    assert_eq!(outputs, expected);
                }
                let curve: Vec<_> = (0..count)
                    .map(|i| med([cumulative[0][i], cumulative[1][i], cumulative[2][i]]))
                    .collect();
                if mode == "original" {
                    base = curve.clone()
                }
                let cross = curve
                    .iter()
                    .zip(&base)
                    .rposition(|(a, b)| a >= b)
                    .map_or(1, |i| i + 2);
                rows[&key][mode] = json!({"ns":med(times),"raw":times,"planning":med(overhead),"validation":med(check),"cross":(cross<=count).then_some(cross),"forecast":predicted,"calls":work,"moved":work*n*4*(2+2*d),"bytes":(bank+1)*n*4,"found":adopted,"available":opportunities});
            }
        }
    }
    rows
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn transform_energy() {
        for n in [1, 64, 1024] {
            let x: Vec<i32> = (0..n).map(|j| j % 17 - 8).collect();
            let sum: i64 = x.iter().map(|&v| i64::from(v * v)).sum();
            for d in 1..=3 {
                let expected = if n == 1 { sum } else { sum << d };
                for odd in [true, false] {
                    assert_eq!(energy(&x, d, odd), expected)
                }
            }
        }
    }
}
