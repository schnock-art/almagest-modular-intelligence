use super::{R, Value, Value::*};
fn relation(x: u16, y: u16, rows: [u64; 64]) -> R<Value> {
    if rows.iter().map(|r| r.count_ones()).sum::<u32>() > 512 {
        return Err("exhausted");
    }
    let mut out = vec![];
    for (i, mask) in rows.into_iter().enumerate() {
        for j in bits(mask) {
            out.push([i as u8, j])
        }
    }
    Ok(Relation((x, y, out)))
}
fn bits(mut m: u64) -> impl Iterator<Item = u8> {
    std::iter::from_fn(move || {
        if m == 0 {
            None
        } else {
            let i = m.trailing_zeros();
            m &= m - 1;
            Some(i as u8)
        }
    })
}
fn rows(r: &[[u8; 2]]) -> [u64; 64] {
    let mut a = [0; 64];
    for &[i, j] in r {
        a[i as usize] |= 1 << j;
    }
    a
}
fn close(mut a: [u64; 64]) -> [u64; 64] {
    for k in 0..64 {
        let b = a[k];
        for r in &mut a {
            if *r & (1 << k) != 0 {
                *r |= b
            }
        }
    }
    a
}
pub(super) fn apply(op: &str, args: &[&Value]) -> R<Value> {
    let yes = |v: bool| Ok(Truth(v.into()));
    match args {
        [Set((_, a))] => Ok(Count(a.count_ones() as u16)),
        [Atom((x, i)), Set((y, b))] if x == y => yes(b & (1 << i) != 0),
        [Set((x, a)), Set((y, b))] if op == "cartesian" => {
            let mut m = [0; 64];
            for i in bits(*a) {
                m[i as usize] = *b;
            }
            relation(*x, *y, m)
        }
        [Set((x, a)), Set((y, b))] if x == y => Ok(Set((
            *x,
            match op {
                "union" => a | b,
                "intersection" => a & b,
                "difference" => a & !b,
                "symmetric_difference" => a ^ b,
                _ => return yes(a & !b == 0),
            },
        ))),
        [Set((x, a)), Relation((u, v, r))] if x == u => {
            let m = rows(r);
            Ok(Set((*v, bits(*a).fold(0, |acc, i| acc | m[i as usize]))))
        }
        [Relation((x, y, r))] => {
            let a = rows(r);
            let mut inv = [0; 64];
            let mut dom = 0u64;
            let mut active = 0u64;
            for &[i, j] in r {
                inv[j as usize] |= 1 << i;
                dom |= 1 << i;
                active |= (1 << i) | (1 << j);
            }
            match op {
                "domain" => Ok(Set((*x, dom))),
                "inverse_relation" => relation(*y, *x, inv),
                _ if x != y => Err("incompatible"),
                "closure" => relation(*x, *x, close(a)),
                _ => yes(close(a) == a
                    && bits(active).all(|i| {
                        let f = a[i as usize];
                        let b = inv[i as usize];
                        f & (1 << i) != 0
                            && if op == "equivalence" {
                                f == b
                            } else {
                                (f & b) == 1 << i && (op != "total_order" || (f | b) == active)
                            }
                    })),
            }
        }
        [Relation((x, y, r)), Relation((u, v, s))] if op == "subrelation" && x == u && y == v => {
            yes(r.iter().all(|p| s.binary_search(p).is_ok()))
        }
        [Relation((x, y, r)), Relation((u, v, s))] if op == "compose_relation" && y == u => {
            let b = rows(s);
            let mut c = [0; 64];
            for &[i, j] in r {
                c[i as usize] |= b[j as usize];
            }
            relation(*x, *v, c)
        }
        [
            Relation((x, y, r)),
            Relation((u, v, s)),
            Relation((p, q, map)),
        ] if x == y && u == v && x == p && u == q => {
            let m = rows(map);
            let b = rows(s);
            if m.iter().any(|z| z.count_ones() > 1) {
                return Err("invalid");
            }
            if r.iter().flatten().any(|i| m[*i as usize] == 0) {
                return Err("insufficient");
            }
            yes(r
                .iter()
                .all(|&[i, j]| b[m[i as usize].trailing_zeros() as usize] & m[j as usize] != 0))
        }
        _ => Err("incompatible"),
    }
}
