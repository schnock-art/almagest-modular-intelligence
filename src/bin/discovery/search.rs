use crate::{graphs::graph, world::draw};
use ami::shortcut::{Op::*, *};
use serde_json::{Value, json};
pub fn path(seed: u64, j: usize) -> Path {
    if j < 6 {
        return graph(seed, j);
    }
    let mut p = vec![A(1 + j as u8)];
    for b in 0..4 {
        p.extend(match draw(seed, j, b) % 6 {
            0 => vec![I],
            1 => vec![U, D],
            2 => vec![M, M],
            3 => vec![R],
            4 => vec![F],
            _ => vec![A(b as u8 + 1)],
        });
    }
    p.push(A(9));
    p
}
pub fn run(seed: u64) -> Value {
    let mut rows = vec![];
    for j in 0..16 {
        let p = path(seed, j);
        let a = propose(&p, false);
        let b = propose(&p, true);
        let violations = a
            .nodes
            .iter()
            .chain(&b.nodes)
            .filter(|n| !verify(&p, &n.path))
            .count();
        let table: Vec<_> = (0..=180).map(|x| execute(&p, x).unwrap()).collect();
        let compressed: Vec<_> = table.iter().step_by(4).copied().collect();
        let task: Vec<_> = table.iter().map(|&y| decision(y, 90, 2)).collect();
        let mut errors = [0u8; 2];
        let mut flips = [0usize; 2];
        for x in 0..=180 {
            let lo = compressed[x / 4] as usize;
            let hi = compressed[(x / 4 + 1).min(45)] as usize;
            let y = execute(&p, x as u16).unwrap();
            assert_eq!(table[x], y);
            assert_eq!(task[x], decision(y, 90, 2));
            for (i, v) in [((4 - x % 4) * lo + x % 4 * hi) / 4, lo]
                .into_iter()
                .enumerate()
            {
                errors[i] = errors[i].max(y.abs_diff(v as u8));
                for h in [1, 90, 180] {
                    for u in [0, 2, 40] {
                        flips[i] += usize::from(decision(y, h, u) != decision(v as u8, h, u));
                        assert_eq!(
                            decision(y, h, u),
                            decision(execute(&b.best().path, x as u16).unwrap(), h, u)
                        );
                    }
                }
            }
        }
        rows.push(json!({"original":ticks(&p),"structural":ticks(&a.best().path),"combined":ticks(&b.best().path),
 "winner":b.best(),"violations":violations,"errors":errors,"flips":flips,"nodes":b.nodes.len(),"edges":b.edges,"expanded":b.expanded}));
    }
    json!( {"paths":rows} )
}
