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
