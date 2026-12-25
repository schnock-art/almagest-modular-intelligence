mod analytical;
mod detect;
mod integrated;
mod locate;
mod net;
mod scale;
mod select;
mod sequence;
mod vision;
#[path = "../study/world.rs"]
#[allow(dead_code)]
mod world;
fn main() {
    let args: Vec<_> = std::env::args().collect();
    let seed = args[2].parse().unwrap();
    let start = std::time::Instant::now();
    let rows = match args[1].as_str() {
        "m3.3.5" => scale::run(seed),
        "m3.4.0" => detect::run(seed),
        "m3.4.1" => locate::run(seed),
        "m3.4.2" => select::run(seed),
        "m3.4.3" => analytical::run(seed),
        "m3.4.4" => net::run(seed),
        "m3.4.5" => sequence::run(seed),
        "m3.4.6" => vision::run(seed, false, false),
        "m3.4.6-grouped" => vision::run(seed, true, false),
        "m3.4.6-stress" => vision::run(seed, true, true),
        "m3.4" => integrated::run(seed),
        _ => panic!("unknown stage"),
    };
    println!(
        "{}",
        serde_json::json!({"seed":seed,"rows":rows,"ns":start.elapsed().as_nanos()as u64})
    );
}
