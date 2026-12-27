//! Private study worker. No M4 identity or production evidence is minted.
use ami::a1::{Bounds, Truth};
use std::io::{self, Write};

fn reading(line: &str, label: &str) -> Option<Bounds> {
    let mut fields = line.split_whitespace();
    if fields.next()? != label {
        return None;
    }
    let number = fields.next()?;
    if fields.next()? != "C" || fields.next().is_some() {
        return None;
    }
    let (whole, part) = number.strip_prefix('-').unwrap_or(number).split_once('.')?;
    if !(1..=2).contains(&whole.len())
        || !(1..=2).contains(&part.len())
        || !whole
            .bytes()
            .chain(part.bytes())
            .all(|c| c.is_ascii_digit())
    {
        return None;
    }
    let step = if part.len() == 1 { 100 } else { 10 };
    let value = (whole.parse::<i64>().ok()? * 1000 + part.parse::<i64>().ok()? * step)
        * if number.starts_with('-') { -1 } else { 1 };
    Some(Bounds {
        lo: value - step / 2,
        hi: value + step / 2,
    })
}

fn joint(text: &str) -> Option<Truth> {
    let mut lines = text.trim().lines();
    let a = reading(lines.next()?, "A")?;
    let b = reading(lines.next()?, "B")?;
    if lines.next().is_some() {
        return None;
    }
    let delta = Bounds {
        lo: b.lo - a.hi,
        hi: b.hi - a.lo,
    };
    let exact = |v| Bounds { lo: v, hi: v };
    Some(
        a.above(exact(0))
            .and(b.above(exact(25000)))
            .and(delta.above(exact(9999))),
    )
}

fn main() {
    for line in io::stdin().lines().map_while(Result::ok) {
        let text = serde_json::from_str::<String>(&line).unwrap_or_default();
        let result = match joint(&text) {
            Some(t) => format!("{t:?}").to_lowercase(),
            None => "refuse".into(),
        };
        println!("{result}");
        io::stdout().flush().unwrap();
    }
}

#[test]
fn boundaries() {
    assert_eq!(joint("A -0.1 C\nB 40.0 C"), Some(Truth::False));
    assert_eq!(joint("A 20.0 C\nB 30.0 C"), Some(Truth::Unknown));
    assert_eq!(joint("A 20.00 C\nB 30.01 C"), Some(Truth::True));
    for x in [
        "B 1.2 C\nA 30.1 C",
        "A 2.3 C\nB 31.2 V",
        "A 2. C\nB 32.1 C",
        "A NaN C\nB 99.0 C",
    ] {
        assert_eq!(joint(x), None);
    }
}
