mod finite;
mod learn;
#[path = "../repair/net.rs"]
#[allow(dead_code)]
mod net;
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
        _ => panic!("unknown study"),
    };
    println!(
        "{}",
        serde_json::json!({"seed":seed,"rows":rows,"ns":start.elapsed().as_nanos()as u64})
    )
}
