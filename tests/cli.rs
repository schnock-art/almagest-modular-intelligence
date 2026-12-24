use std::process::Command;

#[test]
fn cli_success_and_failure_streams() {
    let executable = env!("CARGO_BIN_EXE_ami");
    let success = Command::new(executable)
        .args(["run", "fixtures/converted.json"])
        .output()
        .unwrap();
    assert!(success.status.success());
    assert!(success.stderr.is_empty());
    let value: serde_json::Value = serde_json::from_slice(&success.stdout).unwrap();
    assert_eq!(value["result"]["value"], 2.0);
    for (args, code) in [
        (
            vec!["run", "fixtures/frame-mismatch.json"],
            "frame_mismatch",
        ),
        (vec!["run", "fixtures/time-mismatch.json"], "time_mismatch"),
        (vec!["bench", "--iterations", "0"], "invalid_iterations"),
    ] {
        let output = Command::new(executable).args(args).output().unwrap();
        assert!(!output.status.success());
        assert!(output.stdout.is_empty());
        let error: serde_json::Value = serde_json::from_slice(&output.stderr).unwrap();
        assert_eq!(error["code"], code);
    }
}

#[test]
fn list_uses_library_catalog() {
    let output = Command::new(env!("CARGO_BIN_EXE_ami"))
        .arg("list")
        .output()
        .unwrap();
    assert!(output.status.success());
    let value: serde_json::Value = serde_json::from_slice(&output.stdout).unwrap();
    assert_eq!(value, ami::module_descriptions());
}

#[test]
fn benchmark_reports_and_checks_each_batch() {
    let output = Command::new(env!("CARGO_BIN_EXE_ami"))
        .args(["bench", "--iterations", "25"])
        .output()
        .unwrap();
    assert!(output.status.success());
    let value: serde_json::Value = serde_json::from_slice(&output.stdout).unwrap();
    let paths = value["paths"].as_array().unwrap();
    assert_eq!(paths.len(), 6);
    let expected = paths[0]["checksum"].as_f64().unwrap();
    for path in paths {
        let checks = path["batch_checksums"].as_array().unwrap();
        assert_eq!(checks.len(), 20);
        assert!(
            checks
                .iter()
                .all(|v| (v.as_f64().unwrap() - expected).abs() <= 1e-8)
        );
        let minimum = path["min_ns_per_pair"].as_f64().unwrap();
        let p95 = path["p95_ns_per_pair"].as_f64().unwrap();
        let maximum = path["max_ns_per_pair"].as_f64().unwrap();
        assert!(minimum <= p95 && p95 <= maximum);
    }
}

#[test]
fn m2_cli_exposes_plan_and_intermediates() {
    let exe = env!("CARGO_BIN_EXE_ami");
    let output = Command::new(exe)
        .args(["m2-run", "fixtures/m2.json"])
        .output()
        .unwrap();
    assert!(output.status.success());
    let result: serde_json::Value = serde_json::from_slice(&output.stdout).unwrap();
    assert_eq!(result["plan"]["adapters"][0], "turn_to_deg.v1");
    assert_eq!(
        result["result"]["sources"][0]["observation_id"],
        "synthetic-2"
    );
    assert_eq!(result["result"]["sources"][0]["unit"], "turn");
}

#[test]
fn m21_cli_fallback_and_field_of_view() {
    let exe = env!("CARGO_BIN_EXE_ami");
    let output = Command::new(exe)
        .args(["m21-run", "fixtures/m21-adaptive.json"])
        .output()
        .unwrap();
    assert!(output.status.success());
    let r: serde_json::Value = serde_json::from_slice(&output.stdout).unwrap();
    assert_eq!(r["attempts_used"], 3);
    assert_eq!(r["attempts"][0]["reason"], "exceeds_tolerance");
    assert_eq!(r["sources"][0]["representation"], "longitude_degrees_v1");
    let output = Command::new(exe)
        .args(["m21-fov", "fixtures/m21-fov.json"])
        .output()
        .unwrap();
    assert!(output.status.success());
    let r: serde_json::Value = serde_json::from_slice(&output.stdout).unwrap();
    assert_eq!(r["decision"], "below");
}

#[test]
fn m3_contract_and_sealed_splits() {
    let exe = env!("CARGO_BIN_EXE_ami");
    let output = Command::new(exe).arg("m3-contract").output().unwrap();
    assert!(output.status.success());
    let value: serde_json::Value = serde_json::from_slice(&output.stdout).unwrap();
    assert_eq!(value["receiver"]["hidden_ground_truth_access"], false);
    let output = Command::new(exe)
        .args(["m3-data", "held-out", "fixed"])
        .output()
        .unwrap();
    assert!(!output.status.success());
    assert!(output.stdout.is_empty());
    let error: serde_json::Value = serde_json::from_slice(&output.stderr).unwrap();
    assert_eq!(error["code"], "reserved_split");
}

#[test]
fn m301_contract_hides_parameters_from_candidate_input() {
    let output = Command::new(env!("CARGO_BIN_EXE_ami"))
        .arg("m301-contract")
        .output()
        .unwrap();
    assert!(output.status.success());
    let value: serde_json::Value = serde_json::from_slice(&output.stdout).unwrap();
    assert_eq!(
        value["candidate_input"]["contains_transform_parameters"],
        false
    );
}
