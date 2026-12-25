mod finite;
mod learn;
mod lifetime;
#[path = "../repair/net.rs"]
#[allow(dead_code)]
mod net;
mod pressure;
mod reverse;
mod tree;
#[path = "../study/world.rs"]
#[allow(dead_code)]
mod world;
fn main() {
    let args: Vec<_> = std::env::args().collect();
    let seed = args[2].parse().unwrap();
    let start = std::time::Instant::now();
    let rows = match args[1].as_str() {
        "m3.5.0" => finite::identity(seed),
        "m3.5.1" => finite::mine(seed),
        "m3.5.2" => finite::encapsulate(seed),
        "m3.5.3" => finite::simplify(seed),
        "m3.5.4" => learn::run(seed),
        "m3.5.5" => learn::repairs(seed),
        "m3.5.5-transfer" => learn::transfer(seed),
        "m3.5.6" => tree::run(seed),
        "m3.5.7" => reverse::run(seed),
        "m3.5.8" => pressure::run(seed),
        "m3.5" => lifetime::run(seed),
        _ => panic!("unknown study"),
    };
    println!(
        "{}",
        serde_json::json!({"seed":seed,"rows":rows,"ns":start.elapsed().as_nanos()as u64})
    )
}
