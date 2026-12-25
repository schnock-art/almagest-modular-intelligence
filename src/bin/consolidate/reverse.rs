use crate::world::draw;
use ami::{
    registry::{Registry, Request},
    shortcut::{Op::*, *},
};
use serde_json::{Value, json};
pub fn run(seed: u64) -> Value {
    let mut out = json!({});
    for mode in ["flat", "immediate", "hysteresis"] {
        let mut r = Registry::default();
        let mut p = vec![R, F, A(1 + (draw(seed, 0, 0) % 80) as u8), A(3)];
        let mut history = vec![p.clone()];
        let (
            mut hot,
            mut cooldown,
            mut churn,
            mut errors,
            mut toll,
            mut rent,
            mut duty,
            mut bytes,
            mut incompatible,
        ) = (0, 0, 0, 0, 0, 0, 0, 0, 0);
        let mut recovery = None;
        for i in 0usize..512 {
            let phase = i / 64;
            if i == 192 {
                p.push(M);
                history.push(p.clone())
            }
            let x = (draw(seed, i, 0) % 181) as u16;
            let blocked = matches!(phase, 2 | 5 | 6);
            if blocked
                && r.decompose(
                    i,
                    0,
                    match phase {
                        2 => "tap",
                        5 => "memory",
                        _ => "tolerance",
                    },
                )
            {
                hot = 0
            }
            let req = Request {
                i,
                id: 0,
                path: &p,
                revision: 1 + u64::from(i >= 192),
                workspace: phase != 5,
                shift: false,
                conditional: true,
                monitor: i.is_multiple_of(8),
                fault: i == 288,
                toll: 0,
            };
            if mode != "flat" && !blocked && i >= cooldown && !r.contains(0) {
                r.offer(req, 64, true);
            }
            let active = r.active(0);
            rent += u64::from(r.contains(0));
            duty += usize::from(active);
            incompatible += usize::from(blocked && active);
            let mut y = r.dispatch(req, x);
            if phase == 2 {
                assert_eq!(execute(&p[..1], x), Some(x as u8))
            }
            if active && phase == 1 && draw(seed, i, 1).is_multiple_of(2) {
                hot += 1;
                toll += 70;
                if hot >= if mode == "immediate" { 1 } else { 3 } {
                    if r.decompose(i, 0, "external price") {
                        churn += 1;
                    }
                    if mode == "hysteresis" {
                        cooldown = i + 9
                    }
                    hot = 0;
                }
            } else {
                hot = 0
            }
            if (320..328).contains(&i) {
                y = y.map(|v| (v + 1) % 181)
            }
            if y != execute(&p, x) {
                errors += 1
            } else if i >= 320 && recovery.is_none() {
                recovery = Some(i - 320)
            }
            bytes = bytes.max(
                r.storage()
                    + history
                        .iter()
                        .map(|v| v.capacity() * size_of::<Op>())
                        .sum::<usize>(),
            );
        }
        out[mode] = json!({"cost":r.ledger.total()+rent+toll,"churn":churn,"ledger":r.ledger,"errors":errors,"recovery":recovery,
 "incompatible":incompatible,"active":duty,"bytes":bytes,"history":history,"log":r.log});
    }
    out
}
