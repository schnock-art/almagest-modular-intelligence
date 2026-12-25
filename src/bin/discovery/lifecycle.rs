use crate::{graphs::graph, world::draw};
use ami::{registry::*, shortcut::*};
use serde_json::{Value, json};
fn replay(seed: u64, mode: &str) -> Value {
    let mut path = graph(seed, 1);
    let mut registry = Registry::default();
    let mut violations = 0;
    let mut paused = 0;
    let mut revision = 1;
    let mut growth = vec![];
    for i in 0..256 {
        if i == 32 || i == 64 {
            revision += 1
        }
        if i == 64 {
            path.push(Op::M)
        }
        let r = Request {
            i,
            id: 0,
            path: &path,
            revision,
            workspace: !(96..104).contains(&i),
            shift: i == 128,
            conditional: mode == "conditional",
            monitor: i % 8 == 0,
            toll: if i >= 192 { 100 } else { 0 },
            fault: i == 144,
        };
        if mode != "original" && i >= paused && !registry.contains(0) {
            registry.offer(r, 64, true);
        }
        let x = (draw(seed, i, 0) % 181) as u16;
        let before = registry.ledger.retired;
        let y = registry.dispatch(r, x);
        if registry.ledger.retired > before {
            if registry.log.back().unwrap().reason == "mismatch" {
                paused = 160
            }
            if registry.log.back().unwrap().reason == "price" {
                paused = 256
            }
        }
        violations += usize::from(y != execute(&path, x));
        registry.ledger.bytes = registry.ledger.bytes.max(registry.storage());
        if i % 16 == 0 {
            growth.push(registry.contains(0))
        }
    }
    json!({"cost":registry.ledger.total(),"ledger":registry.ledger,"violations":violations,"log":registry.log,"growth":growth})
}
pub fn run(seed: u64) -> Value {
    let mut out = json!({});
    for name in ["original", "immediate", "conditional"] {
        out[name] = replay(seed, name)
    }
    out
}
