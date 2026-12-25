mod confirm;
mod economics;
mod graphs;
mod integrated;
mod lifecycle;
mod search;
#[path = "../study/world.rs"]
#[allow(dead_code)]
mod world;
fn main() {
    let args: Vec<_> = std::env::args().collect();
    let seed = args[2].parse().unwrap();
    let run = || match args[1].as_str() {
        "m3.3.0" => confirm::run(seed),
        "m3.3.1" => graphs::trace(seed),
        "m3.3.2" => search::run(seed),
        "m3.3.3" => economics::run(seed),
        "m3.3.4" => lifecycle::run(seed),
        "m3.3" => integrated::run(seed),
        _ => panic!("unknown stage"),
    };
    let mut baseline = run();
    baseline.as_object_mut().unwrap().remove("timing");
    let mut timing = vec![];
    let times = [(); 3].map(|_| {
        let now = std::time::Instant::now();
        let mut row = run();
        let ns = now.elapsed().as_nanos() as u64;
        timing.push(row.as_object_mut().unwrap().remove("timing"));
        assert_eq!(row, baseline);
        ns
    });
    println!(
        "{}",
        serde_json::json!({"rows":baseline,"ns":times,"timing":timing})
    );
}
