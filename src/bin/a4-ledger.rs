//! Post-registration R1 integration costs and withdrawal controls.
use ami::{
    abstraction::{Episode, Input},
    semantic::Index,
};
use serde_json::json;
use std::{io, time::Instant};
fn main() {
    for line in io::stdin().lines().map_while(Result::ok) {
        let (rows, qs): (Vec<Episode>, Vec<Input>) = serde_json::from_str(&line).unwrap();
        let start = Instant::now();
        let Ok(mut index) = Index::build("local", &rows) else {
            println!("null");
            continue;
        };
        let built = start.elapsed().as_nanos();
        let stats = index.stats();
        let answers: Vec<_> = qs
            .iter()
            .map(|q| index.apply("local", q).unwrap())
            .collect();
        let served = start.elapsed().as_nanos();
        assert!(index.apply("other", &qs[0]).is_err());
        let revoke = Instant::now();
        assert_eq!(index.revoke(&rows[0].input.id), Ok(2));
        assert!(index.apply("local", &qs[0]).is_err());
        let withdrawn = revoke.elapsed().as_nanos();
        let repair = Instant::now();
        let retry = Index::build("local", &rows[1..]);
        let restored = repair.elapsed().as_nanos();
        if let Ok(ref revised) = retry {
            for (q, expected) in qs.iter().zip(&answers) {
                assert_eq!(revised.apply("local", q), Ok(*expected))
            }
        }
        println!(
            "{}",
            json!([
                answers,
                stats,
                built,
                served - built,
                withdrawn,
                restored,
                retry.is_ok()
            ])
        );
    }
}
