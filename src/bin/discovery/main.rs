mod confirm;
#[path = "../study/world.rs"]
#[allow(dead_code)]
mod world;
fn main() {
    let args: Vec<_> = std::env::args().collect();
    let seed = args[2].parse().unwrap();
    let run = || match args[1].as_str() {
        "m3.3.0" => confirm::run(seed),
        _ => panic!("unknown stage"),
    };
    let baseline = run();
    let times = [(); 3].map(|_| {
        let now = std::time::Instant::now();
        let row = run();
        let ns = now.elapsed().as_nanos() as u64;
        assert_eq!(row, baseline);
        ns
    });
    println!("{}", serde_json::json!({"rows":baseline,"ns":times}));
}
