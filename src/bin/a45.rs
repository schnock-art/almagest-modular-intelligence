//! Bounded angular concept grammar. Rule indices only refer backwards.
use ami::shortcut::{Op, Op::*, execute};
use serde::Deserialize;
use serde_json::{Value, json};
use std::{
    collections::BTreeMap,
    io::{self, BufRead},
    time::Instant,
};

#[derive(Deserialize)]
struct Request {
    history: Vec<Vec<u16>>,
    path: Vec<u16>,
    arm: String,
    n: usize,
    k: u8,
    x: u16,
    unit: String,
    grant: bool,
}
fn op(id: u16, k: u8) -> Op {
    match id {
        0 => M,
        1 => A(k),
        2 => F,
        3 => R,
        _ => unreachable!(),
    }
}
fn elapsed(t: Instant) -> u64 {
    t.elapsed().as_nanos() as u64
}
fn replace(v: &[u16], pair: [u16; 2], id: u16) -> Vec<u16> {
    let mut out = vec![];
    let mut i = 0;
    while i < v.len() {
        if v[i..].starts_with(&pair) {
            out.push(id);
            i += 2
        } else {
            out.push(v[i]);
            i += 1
        }
    }
    out
}
fn expand(id: u16, rules: &[[u16; 2]], out: &mut Vec<u16>) -> Option<()> {
    if out.len() >= 512 {
        return None;
    }
    if id < 4 {
        out.push(id)
    } else {
        for &j in rules.get(id as usize - 4)? {
            if j >= id {
                return None;
            }
            expand(j, rules, out)?
        }
    }
    Some(())
}
fn discover(mut rows: Vec<Vec<u16>>, arm: &str) -> Vec<[u16; 2]> {
    let mut rules = vec![];
    for id in 4..16 {
        let mut freq = BTreeMap::new();
        for row in &rows {
            for w in row.windows(2) {
                if arm == "flat" && w.iter().any(|&x| x >= 4) {
                    continue;
                }
                *freq.entry([w[0], w[1]]).or_insert(0usize) += 1;
            }
        }
        let Some((pair, count)) = freq.into_iter().max_by_key(|(p, n)| {
            if arm == "compression" {
                n.saturating_sub(1) * if p[0] == p[1] { 2 } else { 1 }
            } else {
                *n
            }
        }) else {
            break;
        };
        if count < 2 {
            break;
        }
        rules.push(pair);
        for r in &mut rows {
            *r = replace(r, pair, id)
        }
        if arm == "frequency" {
            break;
        }
    }
    rules
}
fn run(q: Request) -> Value {
    let start = Instant::now();
    let a = q.arm.as_str();
    if !q.grant
        || q.unit != "degree"
        || q.k > 180
        || q.x > 180
        || q.n == 0
        || q.n > 10000
        || q.history.len() > 64
        || q.path.is_empty()
        || q.history
            .iter()
            .chain([&q.path])
            .any(|v| v.len() > 512 || v.iter().any(|&x| x > 3))
    {
        return json!({"reason":"scope","answers":[],"wall":elapsed(start)});
    }
    let t = Instant::now();
    let rules = match a {
        "hierarchy" | "frequency" | "flat" | "compression" => discover(q.history, a),
        "supplied" => vec![[0, 1], [2, 3], [4, 5], [6, 6], [7, 7], [8, 8]],
        "template" => vec![[0, 1], [2, 3], [1, 0], [3, 2]],
        "direct" | "compiled" | "memo" | "cse" | "legacy" => vec![],
        _ => panic!("unknown arm"),
    };
    let search = elapsed(t);
    let t = Instant::now();
    let mut path = q.path.clone();
    for (i, &p) in rules.iter().enumerate() {
        path = replace(&path, p, 4 + i as u16)
    }
    let mut expanded = vec![];
    for &id in &path {
        expand(id, &rules, &mut expanded).unwrap()
    }
    assert_eq!(expanded, q.path);
    let binding = elapsed(t);
    let t = Instant::now();
    let original: Vec<_> = expanded.iter().map(|&id| op(id, q.k)).collect();
    let mut code = original.clone();
    if a == "compiled" {
        let mut sign = 1i32;
        let mut b = 0i32;
        for o in &code {
            match o {
                M => {
                    sign = -sign;
                    b = 180 - b
                }
                A(k) => b += *k as i32,
                _ => (),
            }
        }
        code = if sign == 1 {
            vec![A(b.rem_euclid(181) as u8)]
        } else {
            vec![M, A((b - 180).rem_euclid(181) as u8)]
        };
    }
    if a == "legacy" {
        code = original
            .chunks(8)
            .flat_map(|p| ami::shortcut::propose(p, true).best().path.clone())
            .collect()
    }
    let mut tables: Vec<[u8; 181]> = Vec::new();
    if !rules.is_empty() || a == "cse" {
        for id in 0..4 {
            tables.push(std::array::from_fn(|x| {
                execute(&[op(id, q.k)], x as u16).unwrap()
            }))
        }
        for &[i, j] in &rules {
            let table = std::array::from_fn(|x| tables[j as usize][tables[i as usize][x] as usize]);
            tables.push(table)
        }
    }
    let registration = elapsed(t);
    let t = Instant::now();
    for (i, table) in tables.iter().enumerate().skip(4) {
        let mut raw = vec![];
        expand(i as u16, &rules, &mut raw).unwrap();
        for (x, &value) in table.iter().enumerate() {
            let expected = raw
                .iter()
                .fold(x as u16, |v, &j| execute(&[op(j, q.k)], v).unwrap() as u16);
            assert_eq!(expected, value as u16)
        }
    }
    let validation = elapsed(t);
    let t = Instant::now();
    let mut memo = [None; 181];
    let mut answers = Vec::with_capacity(q.n);
    for j in 0..q.n {
        let x = (q.x as usize + j * 17) % 181;
        let y = if !tables.is_empty() {
            path.iter()
                .fold(x as u8, |v, &id| tables[id as usize][v as usize])
        } else if a == "memo" && memo[x].is_some() {
            memo[x].unwrap()
        } else {
            let v = code
                .chunks(16)
                .fold(x as u8, |v, p| execute(p, v as u16).unwrap());
            memo[x] = Some(v);
            v
        };
        answers.push(y)
    }
    let execution = elapsed(t);
    let wall = elapsed(start);
    json!({"answers":answers,"wall":wall,"rules":rules,"path":path,"stages":[search,binding,registration,validation,execution],"bytes":tables.capacity()*181+rules.capacity()*4+path.capacity()*2+code.capacity()*size_of::<Op>()+size_of_val(&memo)})
}
fn main() {
    for line in io::stdin().lock().lines() {
        println!("{}", run(serde_json::from_str(&line.unwrap()).unwrap()))
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn backward_only() {
        assert!(expand(4, &[[0, 4]], &mut vec![]).is_none());
    }
    #[test]
    fn nested() {
        let r = discover(vec![vec![0, 1, 2, 3]; 6], "hierarchy");
        assert!(r.iter().flatten().any(|&x| x >= 4));
    }
}
