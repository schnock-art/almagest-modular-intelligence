use super::*;
use lifetime::distance;

#[derive(Clone, Copy, PartialEq, Eq)]
struct Node {
    value: Option<u8>,
    version: usize,
    program: Option<[Op; 2]>,
}
fn build(nodes: &[Node], seed: usize, i: usize, event: usize, root: usize) -> Node {
    let changed = i == root && event != 0;
    let version = if i < 8 {
        usize::from(changed)
    } else {
        nodes[i - 8 - i % 8 + (i + 1) % 8]
            .version
            .max(nodes[i - 8].version)
    };
    let value = if changed && matches!(event, 4 | 5 | 7..=9) {
        None
    } else if i < 8 {
        let source = seed + i * 13;
        let base = distance(source, 48 + i);
        Some(match (changed, event) {
            (true, 1) => distance(source + 1, 48 + i),
            (true, 2) => distance(source, 49 + i),
            (true, 3) => base / 2,
            (true, 6) => 180,
            _ => base,
        })
    } else {
        let a = nodes[i - 8 - i % 8 + (i + 1) % 8].value;
        let b = nodes[i - 8].value;
        a.zip(b)
            .map(|(x, y)| ((x as usize + y as usize + distance(seed + i, 32) as usize) % 181) as u8)
    };
    let program = value.map(|k| {
        let p = [M, A(k)];
        assert!(shortcut::verify(&[U, D, F, M, A(k), R], &p));
        p
    });
    Node {
        value,
        version,
        program,
    }
}
pub(super) fn run(q: &Query) -> Value {
    let start = Instant::now();
    let root = q.seed % 8;
    let mut nodes = Vec::new();
    for i in 0..24 {
        nodes.push(build(&nodes, q.seed, i, 0, root))
    }
    let old = nodes.clone();
    let values = |nodes: &[Node]| {
        nodes
            .iter()
            .map(|n| n.program.and_then(|p| shortcut::execute(&p, 180)))
            .collect::<Vec<_>>()
    };
    let initial = values(&old);
    let mut records = Vec::new();
    for event in 1..=9 {
        let t = Instant::now();
        let mut dirty = [false; 24];
        if q.arm == "invalidate" {
            nodes.clear()
        }
        for i in 0..24 {
            dirty[i] = match q.arm.as_str() {
                "full" | "invalidate" => true,
                "repair" | "recheck" if i < 8 => i == root,
                "repair" => dirty[i - 8 - i % 8 + (i + 1) % 8] || dirty[i - 8],
                "recheck" => {
                    nodes[i - 8 - i % 8 + (i + 1) % 8] != old[i - 8 - i % 8 + (i + 1) % 8]
                        || nodes[i - 8] != old[i - 8]
                }
                _ => panic!("unknown repair arm"),
            };
            if dirty[i] {
                let n = build(&nodes, q.seed, i, event, root);
                if nodes.len() == i {
                    nodes.push(n)
                } else {
                    nodes[i] = n
                }
            }
        }
        let repair = ns(t);
        let after = values(&nodes);
        nodes.clone_from(&old);
        records
            .push(json!({"repair":repair,"dirty":dirty,"after":after,"rollback":values(&nodes)}));
    }
    json!({"initial":initial,"records":records,"wall":ns(start)})
}
