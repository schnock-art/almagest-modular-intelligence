//! Independent runtime-input check of the A4.5 affine reduction.
use ami::shortcut::{Op, execute};
use serde::Deserialize;
use serde_json::{Value, json};
use std::{
    hint::black_box,
    io::{self, BufRead},
    time::Instant,
};

#[derive(Deserialize)]
struct Job {
    path: Vec<u8>,
    k: u8,
    inputs: Vec<u16>,
    grant: bool,
    unit: String,
    compiled: bool,
}

fn reduce(path: &[Op]) -> Vec<Op> {
    let mut origin = 0;
    let mut reversed = false;
    for op in path {
        match op {
            Op::M => {
                origin = 180 - origin;
                reversed = !reversed;
            }
            Op::A(k) => origin = (origin + u16::from(*k)) % 181,
            Op::F | Op::R => (),
            _ => unreachable!(),
        }
    }
    if reversed {
        vec![Op::M, Op::A(((origin + 1) % 181) as u8)]
    } else {
        vec![Op::A(origin as u8)]
    }
}
fn eval(path: &[Op], x: u16) -> u8 {
    path.chunks(16)
        .fold(x as u8, |v, c| execute(c, v.into()).unwrap())
}
fn run(q: Job) -> Value {
    let start = Instant::now();
    if !q.grant
        || q.unit != "degree"
        || q.k > 180
        || !(1..=512).contains(&q.path.len())
        || !(1..=10000).contains(&q.inputs.len())
        || q.inputs.iter().any(|&x| x > 180)
        || q.path.iter().any(|&i| i > 3)
    {
        return json!({"reason":"scope"});
    }
    let raw: Vec<_> = q
        .path
        .iter()
        .map(|&i| [Op::M, Op::A(q.k), Op::F, Op::R][i as usize])
        .collect();
    let bind = start.elapsed().as_nanos();
    let t = Instant::now();
    let code = if q.compiled {
        reduce(black_box(&raw))
    } else {
        raw
    };
    let prep = t.elapsed().as_nanos();
    let t = Instant::now();
    let answers: Vec<_> = q
        .inputs
        .into_iter()
        .map(|x| black_box(eval(black_box(&code), black_box(x))))
        .collect();
    let execution = t.elapsed().as_nanos();
    json!({"wall":start.elapsed().as_nanos(),"bind":bind,"prep":prep,"execution":execution,"answers":answers,"ops":code.len()})
}
fn main() {
    for line in io::stdin().lock().lines() {
        let Ok(line) = line else { break };
        println!(
            "{}",
            serde_json::from_str(&line)
                .map(run)
                .unwrap_or(json!({"reason":"input"}))
        );
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn all_degrees() {
        for k in [0, 1, 90, 179, 180] {
            let p = [Op::M, Op::F, Op::A(k), Op::R, Op::A(k)].repeat(19);
            for n in 1..=p.len() {
                let c = reduce(&p[..n]);
                for x in 0..181 {
                    assert_eq!(eval(&p[..n], x), eval(&c, x));
                }
            }
        }
    }
    #[test]
    fn denied() {
        let q = Job {
            path: vec![0],
            inputs: vec![5],
            k: 1,
            grant: false,
            unit: "degree".into(),
            compiled: true,
        };
        assert_eq!(run(q)["reason"], "scope");
    }
}
