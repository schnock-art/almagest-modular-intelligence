//! Local study interface. No persistent or production permissions.
use ami::abstraction::{Episode, Input, Rule, catalogue, discover};
use serde_json::{Value, json};
use std::{
    hint::black_box,
    io::{self, Write},
    time::Instant,
};
fn run(cmd: &str, data: Value, space: &[Rule]) -> Result<Value, &'static str> {
    match cmd {
        "space" => Ok(json!(space)),
        "fit" => {
            let (rows, naive): (Vec<Episode>, bool) =
                serde_json::from_value(data).map_err(|_| "episode")?;
            let start = Instant::now();
            let r = discover(space, &rows, naive)?;
            let ns = start.elapsed().as_nanos();
            let bytes = serde_json::to_vec(&r).unwrap().len();
            Ok(json!({"record":r,"ns":ns,"bytes":bytes}))
        }
        "execute" => {
            let (r, qs): (Rule, Vec<Input>) =
                serde_json::from_value(data).map_err(|_| "binding")?;
            if !space.contains(&r) {
                return Err("outside grammar");
            }
            let start = Instant::now();
            let out: Vec<_> = qs.iter().map(|x| r.execute(x)).collect();
            Ok(json!([start.elapsed().as_nanos(), out]))
        }
        "life" => {
            let (mode, episodes, queries, given, n, loops): (
                String,
                Vec<Episode>,
                Vec<Input>,
                Option<Rule>,
                usize,
                usize,
            ) = serde_json::from_value(data).map_err(|_| "lifetime")?;
            if n > 10000
                || queries.is_empty()
                || loops > 1000
                || !matches!(
                    mode.as_str(),
                    "fresh" | "semantic" | "combined" | "manual" | "compiled"
                )
            {
                return Err("budget");
            }
            let start = Instant::now();
            let mut checksum = 0;
            for _ in 0..loops {
                let mut cache = None;
                let mut receipt = None;
                let mut archive = None;
                if mode == "manual" {
                    cache = given
                } else if mode != "fresh" {
                    let r = discover(space, black_box(&episodes), false)?;
                    cache = r.accepted();
                    if mode != "compiled" {
                        receipt = Some(r)
                    }
                    if mode == "combined" {
                        archive = Some(episodes.clone())
                    }
                }
                for i in 0..n {
                    let q = black_box(&queries[i % queries.len()]);
                    let rule = if mode == "fresh" {
                        discover(space, black_box(&episodes), false)?.accepted()
                    } else {
                        cache
                    };
                    let output = rule.ok_or("abstain")?.execute(q)?;
                    checksum += usize::from(black_box(output));
                }
                black_box((receipt, archive));
            }
            Ok(json!([start.elapsed().as_nanos(), checksum]))
        }
        _ => Err("action"),
    }
}
fn main() {
    assert!(!black_box(cfg!(debug_assertions)));
    let space = catalogue();
    for line in io::stdin().lines().map_while(Result::ok) {
        let r = serde_json::from_str::<(String, Value)>(&line)
            .map_err(|_| "request")
            .and_then(|(k, v)| run(&k, v, &space));
        println!("{}", r.unwrap_or_else(|s| json!({"refusal":s})));
        io::stdout().flush().unwrap()
    }
}
