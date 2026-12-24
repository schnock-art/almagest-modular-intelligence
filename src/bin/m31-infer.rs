//! JSON-lines bridge for cross-runtime functional verification.
use ami::m31_model::Artifact;
use serde::Deserialize;
use std::io::{self, BufRead, Write};
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Request {
    artifact: Artifact,
    inputs: Vec<[f64; 4]>,
}
fn main() {
    let stdin = io::stdin();
    let mut stdout = io::BufWriter::new(io::stdout().lock());
    for line in stdin.lock().lines() {
        let result = (|| -> Result<serde_json::Value, String> {
            let line = line.map_err(|e| e.to_string())?;
            let request: Request = serde_json::from_str(&line).map_err(|e| e.to_string())?;
            request.artifact.validate().map_err(|e| format!("{e:?}"))?;
            let values: Result<Vec<_>, _> = request
                .inputs
                .into_iter()
                .map(|x| request.artifact.infer(x))
                .collect();
            Ok(serde_json::json!({"values":values.map_err(|e|format!("{e:?}"))?}))
        })();
        let value = match result {
            Ok(v) => v,
            Err(e) => serde_json::json!({"error":e}),
        };
        writeln!(stdout, "{value}").unwrap();
        stdout.flush().unwrap();
    }
}
