# Working on Almagest Modular Intelligence

Begin with [the overview](README.md), [port contracts](docs/architecture.md) and [the M1 brief](docs/m1.md). The [research roadmap](docs/research.md) separates future experiments from the current implementation.

## First assignment

If asked to implement M1, deliver the complete CPU reference path, CLI, fixtures, tests and reproducible measurement described in the brief. Keep the change small enough to review as one unit. The default implementation choice is one Rust package with a library and an `ami` binary. This choice applies to M1. The interface is intended to work across languages.

- Keep the solver independent of the CLI and registry. Use one planner for inspection and execution. Avoid special cases keyed to fixture names.
- Make representation changes visible in the plan. Check meaning, units and version before execution. Preserve failure reasons.
- Keep fixtures synthetic and local. M1 needs no model downloads, training, GPU, remote service, plugin system or persistent database.
- Use the CLI as the first agent interface. Future MCP tools and skills can call the same library operations.
- Document changes to the public contract alongside the code. If an experiment changes a design assumption, record the evidence and the revised assumption.
- Update the README status and provide working commands once the binary exists. Commit the application's lockfile.

## Verification for a Rust implementation

```sh
cargo fmt --check
cargo clippy --all-targets -- -D warnings
cargo test --all-targets
cargo build --release
```

Run the success and failure examples and the release benchmark in the brief. Report the commands actually run, any skipped checks and why, and the measurement environment. Clearly distinguish observed measurements from estimates and research targets. Keep generated benchmark output, model weights and caches outside version control.
