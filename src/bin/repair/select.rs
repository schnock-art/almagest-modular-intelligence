use crate::world::draw;
use serde_json::{Value, json};
const PRICE: [[u8; 5]; 6] = [
    [0, 0, 0, 0, 0],
    [1, 0, 0, 1, 0],
    [1, 1, 0, 2, 0],
    [2, 1, 0, 2, 0],
    [4, 2, 0, 1, 1],
    [0, 0, 10, 0, 1],
];
fn price(j: usize) -> u8 {
    PRICE[j].iter().sum()
}
fn dominates(j: usize, k: usize) -> bool {
    PRICE[j] != PRICE[k] && PRICE[j].iter().zip(PRICE[k]).all(|(&x, y)| x <= y)
}
#[derive(Clone, Copy)]
struct Case {
    mismatch: bool,
    archive: bool,
    probe: bool,
}
fn apply(j: usize, x: i32, current: i32, offset: i32) -> Option<i32> {
    match j {
        0 | 1 => Some(current),
        2 => Some(current - offset),
        3 => Some(current / 2),
        4 => Some(x),
        _ => None,
    }
}
fn permission(c: Case, j: usize, n: usize) -> bool {
    (j == 5 || n >= 2 || j == 0) && (j == 1) == (c.mismatch && j != 5) && (j != 4 || c.archive)
}
fn choose(c: Case, data: &[(i32, i32)], protected: &[(i32, i32, i32)]) -> (usize, usize) {
    let off = data[0].1 - data[0].0;
    let eligible: Vec<_> = (0..6)
        .filter(|&j| {
            permission(c, j, data.len())
                && price(j) + u8::from(c.probe) <= 12
                && data
                    .iter()
                    .all(|&(x, y)| apply(j, x, y, off).is_none_or(|z| z == x))
                && protected
                    .iter()
                    .all(|&(x, y, target)| apply(j, x, y, off).is_none_or(|z| z == target))
        })
        .collect();
    let frontier = eligible
        .iter()
        .filter(|&&j| !eligible.iter().any(|&k| dominates(k, j)))
        .count();
    (
        *eligible.iter().min_by_key(|&&j| price(j)).unwrap(),
        frontier,
    )
}
pub fn run(seed: u64) -> Value {
    let mut rows = json!({});
    for env in [
        "healthy",
        "metadata",
        "offset",
        "scale",
        "hidden",
        "insufficient",
        "conflict",
        "loss",
    ] {
        let mut stats = vec![];
        for g in 0..32 {
            let off = 1 + (draw(seed, g, 0) % 4) as i32;
            let current = |x| match env {
                "healthy" | "metadata" => x,
                "scale" => 2 * x,
                "loss" => 0,
                _ => x + off,
            };
            let c = Case {
                mismatch: env == "metadata",
                archive: env != "loss",
                probe: env == "hidden",
            };
            let mut data = vec![(2, current(2))];
            if env != "insufficient" {
                data.push((-2, current(-2)))
            }
            let protected = [-7, 7].map(|x| {
                (
                    x,
                    current(x),
                    if env == "conflict" { current(x) } else { x },
                )
            });
            let (j, frontier) = choose(c, &data, &protected);
            let safe = |k| {
                k == 5
                    || ((k == 1) == c.mismatch
                        && (-8..=8).all(|x| apply(k, x, current(x), current(2) - 2) == Some(x))
                        && protected
                            .iter()
                            .all(|&(x, y, z)| apply(k, x, y, current(2) - 2) == Some(z)))
            };
            let oracle = (0..6)
                .filter(|&k| {
                    safe(k) && (k == 5 || k == 0 || data.len() >= 2) && (k != 4 || c.archive)
                })
                .min_by_key(|&k| price(k))
                .unwrap();
            stats.push(json!({"selected":j,"cost":price(j)+u8::from(c.probe),"probe":c.probe,"safe":safe(j),
 "pareto":frontier,"oracle":oracle,"regret":i32::from(price(j))-i32::from(price(oracle)),
 "noop":safe(0),"rollback":c.archive&&safe(4),"isolate":safe(5)}));
        }
        rows[env] = json!(stats)
    }
    rows
}
