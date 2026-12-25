use crate::world::draw;
use ami::shortcut::{Op::*, *};
use serde::Serialize;
use serde_json::{Value, json};
use std::time::Instant;

pub fn word(s: &str, k: u8) -> Path {
    s.bytes()
        .flat_map(|c| match c {
            b'a' => [R, F],
            b'b' => [M, A(k)],
            b'c' => [I, A(3)],
            _ => unreachable!(),
        })
        .collect()
}
#[derive(Clone, Debug, Serialize)]
pub struct Definition {
    pub original: Path,
    pub body: Path,
    pub children: Vec<Path>,
    pub depth: usize,
}
#[derive(Default, Clone, Debug, Serialize)]
pub struct Book {
    pub entries: Vec<Definition>,
}
#[derive(Default, Clone, Debug, Serialize)]
pub struct Bill {
    pub edges: u64,
    pub dispatch: u64,
    pub execution: u64,
    pub search: u64,
    pub construction: u64,
    pub proof: u64,
    pub trace: u64,
    pub rent: u64,
    pub retire: u64,
    pub feedback: u64,
    pub monitor: u64,
    pub repair: u64,
}
impl Bill {
    pub fn total(&self) -> u64 {
        self.edges
            + self.dispatch
            + self.execution
            + self.search
            + self.construction
            + self.proof
            + self.trace
            + self.rent
            + self.retire
            + self.feedback
            + self.monitor
            + self.repair
    }
}
impl Book {
    pub fn add(
        &mut self,
        p: Path,
        children: Vec<Path>,
        compile: bool,
        uses: Option<u64>,
        bill: &mut Bill,
    ) -> bool {
        if self.entries.iter().any(|x| x.original == p) || !valid(&p) {
            return false;
        }
        let depth = 1 + children
            .iter()
            .filter_map(|c| {
                self.entries
                    .iter()
                    .find(|d| &d.original == c)
                    .map(|d| d.depth)
            })
            .max()
            .unwrap_or(0);
        let body = if compile {
            let search = propose(&p, true);
            let (d, c, v) = setup(&search);
            bill.search += d as u64;
            let best = search.best();
            if uses.is_some_and(|n| {
                n * u64::from(ticks(&p) - ticks(&best.path)) <= u64::from(d + c + v)
            }) {
                return false;
            }
            assert!(proof(&p, best));
            bill.construction += c as u64;
            bill.proof += v as u64;
            best.path.clone()
        } else {
            bill.construction += 1;
            p.clone()
        };
        self.entries.push(Definition {
            original: p,
            body,
            children,
            depth,
        });
        true
    }
    pub fn manual(k: u8, bill: &mut Bill) -> Self {
        let mut book = Self::default();
        for key in ["a", "b", "c"] {
            book.add(word(key, k), vec![], true, None, bill);
        }
        book
    }
    pub fn mine(
        &mut self,
        history: &[Path],
        limit: usize,
        compile: bool,
        economic: bool,
        bill: &mut Bill,
    ) {
        for _ in 0..2 {
            if self.entries.len() >= limit {
                return;
            }
            let mut pairs: Vec<(Vec<Path>, u64)> = vec![];
            for p in history {
                let mut tokens = vec![];
                let mut tail = p.as_slice();
                while !tail.is_empty() {
                    let len = self
                        .entries
                        .iter()
                        .filter(|d| tail.starts_with(&d.original))
                        .map(|d| d.original.len())
                        .max()
                        .unwrap_or(1);
                    tokens.push(tail[..len].to_vec());
                    tail = &tail[len..];
                }
                for pair in tokens.windows(2) {
                    bill.search += 1;
                    if pair[0].len() + pair[1].len() > 12 {
                        continue;
                    }
                    if let Some((_, n)) = pairs.iter_mut().find(|(a, _)| a == pair) {
                        *n += 1
                    } else {
                        pairs.push((pair.to_vec(), 1))
                    }
                }
            }
            pairs.sort_by_key(|(_, n)| std::cmp::Reverse(*n));
            let Some((children, n)) = pairs
                .into_iter()
                .find(|(p, n)| *n >= 2 && !self.entries.iter().any(|e| e.original == p.concat()))
            else {
                return;
            };
            if !self.add(
                children.concat(),
                children,
                compile,
                economic.then_some(n),
                bill,
            ) {
                return;
            }
        }
    }
    // Every edge covers an exact contiguous sequence. The dynamic program
    // minimizes callable steps, using each primitive as the fallback edge.
    pub fn plan(&self, p: &[Op], bill: &mut Bill) -> Vec<usize> {
        let mut depth = vec![usize::MAX; p.len() + 1];
        depth[0] = 0;
        let mut prev = vec![(0, 0); p.len() + 1];
        for i in 0..p.len() {
            let mut relax = |j, id| {
                bill.edges += 1;
                if depth[i] + 1 < depth[j] {
                    depth[j] = depth[i] + 1;
                    prev[j] = (i, id)
                }
            };
            relax(i + 1, usize::MAX);
            for (id, d) in self.entries.iter().enumerate() {
                if p[i..].starts_with(&d.original) {
                    relax(i + d.original.len(), id)
                }
            }
        }
        let mut i = p.len();
        let mut ids = vec![];
        while i > 0 {
            let (j, id) = prev[i];
            ids.push(id);
            i = j;
        }
        ids.reverse();
        ids
    }
    pub fn execute(&self, p: &[Op], ids: &[usize], x: u16, bill: &mut Bill) -> Option<u8> {
        let mut y = x;
        let mut at = 0;
        for &id in ids {
            let body = if id == usize::MAX {
                let v = p.get(at..at + 1)?;
                at += 1;
                v
            } else {
                let d = self.entries.get(id)?;
                if !p[at..].starts_with(&d.original) {
                    return None;
                }
                at += d.original.len();
                &d.body
            };
            bill.dispatch += 1;
            bill.execution += ticks(body) as u64;
            y = execute(body, y)? as u16;
        }
        (at == p.len()).then_some(y as u8)
    }
}
pub const NOVEL: [&str; 4] = ["ababc", "cabab", "abcac", "bababc"];
fn run_mode(seed: u64, name: &str) -> Value {
    let mut bill = Bill::default();
    let mut book = if name == "manual" {
        Book::manual(7, &mut bill)
    } else {
        Book::default()
    };
    let mut growth = vec![];
    for (j, families) in [["a", "b"], ["ab", "ac"], ["abc", "bab"], ["abcab", "babac"]]
        .iter()
        .enumerate()
    {
        let mut history = vec![];
        for i in 0..32 {
            let p = word(families[i % 2], 7);
            let x = (draw(seed, j * 32 + i, 0) % 181) as u16;
            let plan = book.plan(&p, &mut bill);
            assert_eq!(book.execute(&p, &plan, x, &mut bill), execute(&p, x));
            history.push(p);
        }
        match name {
            "auto" | "wrapper" | "economic" => book.mine(
                &history,
                8,
                name != "wrapper",
                name == "economic",
                &mut bill,
            ),
            "oracle" => {
                for p in &history {
                    for len in 2..=p.len() {
                        for part in p.windows(len) {
                            book.add(part.to_vec(), vec![], true, None, &mut bill);
                        }
                    }
                }
            }
            _ => (),
        }
        growth.push(book.entries.len());
    }
    let prep = bill.total();
    let before = bill.edges;
    let (mut success, mut reuse, mut invalid, mut calls, mut plan_ns, mut execute_ns, mut bound) =
        (0, 0, 0, 0, 0, 0, 0);
    for i in 0..128 {
        let p = word(NOVEL[i % 4], 7);
        let x = (draw(seed, i + 128, 0) % 181) as u16;
        let now = Instant::now();
        let ids = book.plan(&p, &mut bill);
        plan_ns += now.elapsed().as_nanos() as u64;
        calls += ids.len();
        if ids.len() > 4 || bill.total() >= 100000 {
            continue;
        }
        let now = Instant::now();
        let y = book.execute(&p, &ids, x, &mut bill);
        execute_ns += now.elapsed().as_nanos() as u64;
        let macros = ids.iter().filter(|&&id| id != usize::MAX).count();
        reuse += macros;
        bound = bound.max(macros);
        invalid += usize::from(y != execute(&p, x));
        success += usize::from(y == execute(&p, x) && bill.total() <= 100000);
    }
    let affected = book
        .entries
        .iter()
        .filter(|d| d.original.contains(&R))
        .count();
    let depth = book.entries.iter().map(|e| e.depth).max().unwrap_or(0);
    json!({"prep":prep,"cost":bill.total(),"edges":bill.edges-before,"bill":bill,"growth":growth,"depth":depth,
 "success":success,"errors":invalid,"calls":calls,"reuse":reuse,"affected":affected,"max_bound":bound,"plan_ns":plan_ns,"execute_ns":execute_ns,"book":book})
}
pub fn run(seed: u64) -> Value {
    let mut rows = json!({});
    for m in ["flat", "manual", "auto", "wrapper", "economic", "oracle"] {
        rows[m] = run_mode(seed, m)
    }
    rows
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn transfer_without_memorization() {
        let mut b = Book::default();
        let mut bill = Bill::default();
        let history = vec![word("ab", 7); 12];
        b.mine(&history, 8, true, true, &mut bill);
        assert!(!b.entries.is_empty());
        let test = word("abc", 7);
        let plan = b.plan(&test, &mut bill);
        assert!(plan.len() < test.len());
        for x in (0..=181).chain([u16::MAX]) {
            assert_eq!(b.execute(&test, &plan, x, &mut bill), execute(&test, x))
        }
        assert_eq!(b.execute(&word("cbc", 7), &plan, 10, &mut bill), None);
    }
}
