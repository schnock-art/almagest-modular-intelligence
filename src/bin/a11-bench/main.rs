mod suite;
use std::io::{self, Write};
fn main() {
    assert!(!std::hint::black_box(cfg!(debug_assertions)));
    if std::env::args().nth(1).as_deref() == Some("coverage") {
        println!("{}", suite::coverage());
        return;
    }
    let mut lines = io::stdin().lines();
    while let Some(line) = lines.next() {
        let (level, width, stage, n): (usize, usize, String, usize) =
            serde_json::from_str(&line.unwrap()).unwrap();
        suite::workload(level, width, &stage, 256, || {}, || [0; 2]);
        let row = suite::workload(
            level,
            width,
            &stage,
            n,
            || {
                println!("ready");
                io::stdout().flush().unwrap();
                assert_eq!(lines.next().unwrap().unwrap(), "go");
            },
            || [0; 2],
        );
        println!("{row}");
        io::stdout().flush().unwrap();
    }
}
