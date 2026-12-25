//! Synthetic knowledge studies. Only environment and scoring code use draw.
mod acquisition;
mod historical;
mod network;
#[path = "../study/world.rs"]
#[allow(dead_code)]
mod world;
use serde::Serialize;
use serde_json::{Value, json};
use std::time::Instant;
use world::draw;
#[derive(Default, Serialize, Clone)]
struct Bill {
    obs: usize,
    fit: usize,
    work: usize,
    validation: usize,
    storage: usize,
    planning: usize,
    maintenance: usize,
    bytes: usize,
    transport: usize,
    correct: usize,
    wrong: usize,
    refused: usize,
}
impl Bill {
    fn cpu(&self) -> usize {
        self.obs
            + self.fit
            + self.work
            + self.validation
            + self.storage
            + self.planning
            + self.maintenance
    }
    fn loss(&self) -> usize {
        self.cpu() + self.transport + 500 * self.refused + 1000 * self.wrong
    }
    fn send(&mut self, bytes: usize, price: usize) {
        self.bytes += bytes;
        self.transport += bytes * price;
    }
    fn score(&mut self, y: Option<u8>, truth: u8) {
        match y {
            None => self.refused += 1,
            Some(v) if v == truth => self.correct += 1,
            _ => self.wrong += 1,
        }
    }
}
#[derive(Clone, Copy, PartialEq, Debug)]
struct Line(u8, u8);
type Points = Vec<(u8, u8)>;
impl Line {
    fn at(self, x: u8) -> u8 {
        self.0 * (x % 16) + self.1
    }
    fn observe(self, n: u8, b: &mut Bill) -> Points {
        b.obs += usize::from(n);
        (0..n).map(|x| (x, self.at(x))).collect()
    }
    fn packet(self) -> [u8; 2] {
        [self.0, self.1]
    }
}
fn truth(s: u64, j: usize) -> Line {
    Line(1 + (draw(s, j, 0) % 4) as u8, (draw(s, j, 1) % 100) as u8)
}
fn input(s: u64, i: usize) -> u8 {
    8 + (draw(s, 1000 + i, 3) % 8) as u8
}
fn receive([a, c]: [u8; 2], b: &mut Bill) -> Option<Line> {
    b.validation += 1;
    ((1..=4).contains(&a) && c < 100).then_some(Line(a, c))
}
fn fit(points: &[(u8, u8)], b: &mut Bill) -> Option<Line> {
    let &(0, c) = points.first()? else {
        return None;
    };
    let &(_, y) = points.iter().find(|p| p.0 == 1)?;
    b.fit += 1;
    let a = y.checked_sub(c)?;
    if !(1..=4).contains(&a) || c >= 100 {
        return None;
    }
    let m = Line(a, c);
    for &(x, y) in points {
        b.fit += 1;
        if x >= 16 || m.at(x) != y {
            return None;
        }
    }
    Some(m)
}
fn chain(lines: &[Line], x: u8) -> u8 {
    lines.iter().fold(x, |v, m| m.at(v))
}
fn arms(names: &[&str], mut f: impl FnMut(&str, &mut Bill) -> Value) -> Value {
    let mut result = json!({});
    for &name in names {
        let start = Instant::now();
        let mut b = Bill::default();
        let cells = f(name, &mut b);
        let ns = start.elapsed().as_nanos() as u64;
        result[name] = json!({"loss":b.loss(),"bill":b,"cells":cells,"ns":ns});
    }
    result
}
fn run(s: u64, stage: &str) -> Value {
    match stage {
        "m3.7.0" => acquisition::economics(s),
        "m3.7.1" => acquisition::private(s),
        "m3.7.2" => historical::retain(s),
        "m3.7.3" => acquisition::teach(s),
        "m3.7.4" => acquisition::compose(s),
        "m3.7.5" => acquisition::generations(s),
        "m3.7-continuity" => historical::replace(s),
        "m3.7-origin" => historical::origin(s),
        _ => network::run(s, stage),
    }
}
fn main() {
    let args: Vec<_> = std::env::args().collect();
    let seed = args[2].parse().unwrap();
    let start = Instant::now();
    let rows = run(seed, &args[1]);
    println!(
        "{}",
        json!({"seed":seed,"rows":rows,"ns":start.elapsed().as_nanos() as u64})
    );
}
#[test]
fn independent_checks() {
    let mut b = Bill::default();
    assert_eq!(fit(&[(0, 1)], &mut b), None);
    assert_eq!(fit(&[(0, 1), (1, 3), (0, 2)], &mut b), None);
    assert_eq!(receive([0, 2], &mut b), None);
    for a in 1..=4 {
        for c in 0..100 {
            let m = Line(a, c);
            assert_eq!(fit(&m.observe(2, &mut b), &mut b), Some(m));
        }
    }
}
