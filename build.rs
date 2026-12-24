use std::{env, fs, path::PathBuf};
fn main() {
    // Compile an unmodified copy of the frozen generator in a private module;
    // a narrow wrapper can then generate an allowed group without materializing
    // the forbidden audit part of the old validation exporter.
    let source = fs::read_to_string("src/m3.rs").expect("frozen M3.0 source");
    let (header, body) = source.split_once('\n').expect("frozen source header");
    assert_eq!(
        header.trim_end_matches('\r'),
        "//! Frozen M3.0 synthetic source, directional receiver, and untrained baselines."
    );
    fs::write(
        PathBuf::from(env::var_os("OUT_DIR").unwrap()).join("m31_frozen.rs"),
        body,
    )
    .unwrap();
    println!("cargo:rerun-if-changed=src/m3.rs");
}
