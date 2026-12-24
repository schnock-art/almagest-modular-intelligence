use ami::m2::{self, Config, Decision, Input, M2Error, Registry};
use std::f64::consts::PI;

fn config(a: &str, b: &str, solver: &str) -> Config {
    Config {
        producer_a: a.into(),
        producer_b: b.into(),
        solver: solver.into(),
        threshold: 10.0,
        max_uncertainty: 4.0,
    }
}
fn reference(t: f64, channel: usize) -> f64 {
    180.0 + 90.0 * ((t + 4.0 * channel as f64) * PI / 8.0).sin()
}
fn input(t: f64) -> Input {
    Input {
        timestamp: t,
        observation_id: "observation".into(),
    }
}

#[test]
fn independently_composable_producers_and_solvers() {
    let reg = Registry::default();
    let names = [
        "periodic_analytic.v1",
        "linear_table.v1",
        "relu_piecewise.v1",
        "indexed_piecewise.v1",
    ];
    for producer in names {
        let mut max_error: f64 = 0.0;
        for solver in ["separation_arithmetic.v1", "separation_trigonometric.v1"] {
            let plan = m2::plan(&config(producer, producer, solver), &reg).unwrap();
            for i in 0..2001 {
                let t = (i as f64 + 0.317) * 16.0 / 2002.0;
                let item = input(t);
                let value = m2::execute(&item, &plan, &reg).unwrap();
                let a = reference(t, 0);
                let b = reference(t, 1);
                let raw = (a - b).abs();
                let expected = raw.min(360.0 - raw);
                let err = (value.distance_deg - expected).abs();
                max_error = max_error.max(err);
                assert!(
                    err <= value.uncertainty_deg,
                    "{producer} {solver} {t} {err}"
                );
                if value.decision != Decision::Abstain {
                    assert_eq!(value.decision == Decision::Below, expected < 10.0);
                }
            }
        }
        if producer == names[0] {
            assert!(max_error < 1e-10);
        }
    }
    for t in [0.0, 0.5, 1.0, 2.123, 12.999, 15.999, 16.0] {
        let item = input(t);
        let mut values = Vec::new();
        for producer in &names[1..] {
            let p = m2::plan(
                &config(producer, producer, "separation_arithmetic.v1"),
                &reg,
            )
            .unwrap();
            values.push(m2::execute(&item, &p, &reg).unwrap().converted_degrees);
        }
        for v in &values[1..] {
            for i in 0..2 {
                assert!((values[0][i] - v[i]).abs() < 1e-10);
            }
        }
    }
}

#[test]
fn batch_validates_and_reuses_intermediates() {
    let mut reg = Registry::default();
    let p = m2::plan(
        &config(
            "periodic_analytic.v1",
            "linear_table.v1",
            "separation_trigonometric.v1",
        ),
        &reg,
    )
    .unwrap();
    let mut inputs = vec![
        input(0.0),
        input(2.123),
        input(16.0),
        input(16.01),
        input(f64::NAN),
        input(4.0),
    ];
    inputs[5].observation_id.clear();
    let mut output = vec![None; inputs.len()];
    m2::execute_batch(&inputs, &p, &reg, &mut output).unwrap();
    for (item, entry) in inputs.iter().zip(&output) {
        let scalar = m2::execute(item, &p, &reg);
        assert_eq!(
            serde_json::to_value(scalar).unwrap(),
            serde_json::to_value(entry.as_ref().unwrap()).unwrap()
        );
    }
    let result = output[1].as_ref().unwrap().as_ref().unwrap();
    let reuse = m2::evaluate_intermediates(result.sources.clone(), &p, &reg).unwrap();
    assert_eq!(reuse.distance_deg, result.distance_deg);
    let mut wrong = result.sources.clone();
    wrong[1].observation_id = "different";
    assert_eq!(
        m2::evaluate_intermediates(wrong, &p, &reg).unwrap_err(),
        M2Error::IncompatibleContract
    );
    let mut wrong = result.sources.clone();
    wrong[0].unit = "deg";
    assert_eq!(
        m2::evaluate_intermediates(wrong, &p, &reg).unwrap_err(),
        M2Error::IncompatibleContract
    );
    let mut wrong = result.sources.clone();
    wrong[0].uncertainty_deg = -1.0;
    assert_eq!(
        m2::evaluate_intermediates(wrong, &p, &reg).unwrap_err(),
        M2Error::IncompatibleContract
    );
    let mut wrong = result.sources.clone();
    wrong[1].timestamp += 1.0;
    assert_eq!(
        m2::evaluate_intermediates(wrong, &p, &reg).unwrap_err(),
        M2Error::IncompatibleContract
    );
    let mut too_short = vec![None];
    assert_eq!(
        m2::execute_batch(&inputs, &p, &reg, &mut too_short),
        Err(M2Error::OutputLength)
    );
    assert!(too_short[0].is_none());
    let module = reg
        .modules
        .iter()
        .copied()
        .find(|m| m.implementation == "turn_to_deg.v1")
        .unwrap();
    reg.modules.push(module);
    let snapshot = serde_json::to_value(&output).unwrap();
    assert_eq!(
        m2::execute_batch(&inputs, &p, &reg, &mut output),
        Err(M2Error::StalePlan)
    );
    assert_eq!(snapshot, serde_json::to_value(&output).unwrap());
    assert_eq!(
        m2::execute(&inputs[0], &p, &reg).unwrap_err(),
        M2Error::StalePlan
    );
}

#[test]
fn solvers_agree_on_wraparound_and_contracts() {
    let reg = Registry::default();
    let item = input(1.0);
    let cfg = config(
        "linear_table.v1",
        "linear_table.v1",
        "separation_arithmetic.v1",
    );
    let p = m2::plan(&cfg, &reg).unwrap();
    let original = m2::execute(&item, &p, &reg).unwrap();
    for (a, b) in [(359.0, 1.0), (0.0, 180.0), (359.9, 0.1)] {
        let mut sources = original.sources.clone();
        sources[0].value = a;
        sources[1].value = b;
        let arithmetic = m2::evaluate_intermediates(sources.clone(), &p, &reg).unwrap();
        let mut alternate = cfg.clone();
        alternate.solver = "separation_trigonometric.v1".into();
        let trig_plan = m2::plan(&alternate, &reg).unwrap();
        let trig = m2::evaluate_intermediates(sources, &trig_plan, &reg).unwrap();
        assert!((arithmetic.distance_deg - trig.distance_deg).abs() < 1e-10);
    }
}

#[test]
fn tolerance_and_threshold_abstention() {
    let reg = Registry::default();
    let mut cfg = config(
        "linear_table.v1",
        "linear_table.v1",
        "separation_arithmetic.v1",
    );
    cfg.max_uncertainty = 0.0;
    let p = m2::plan(&cfg, &reg).unwrap();
    assert_eq!(
        m2::execute(&input(2.0), &p, &reg).unwrap().decision,
        Decision::Abstain
    );
    cfg.max_uncertainty = 4.0;
    cfg.threshold = 1.0;
    let p = m2::plan(&cfg, &reg).unwrap();
    assert_eq!(
        m2::execute(&input(2.0), &p, &reg).unwrap().decision,
        Decision::Abstain
    );
    cfg.threshold = f64::NAN;
    assert_eq!(m2::plan(&cfg, &reg).unwrap_err(), M2Error::InvalidThreshold);
}

#[test]
fn executable_catalog_and_route_invalidation() {
    let mut registry = Registry::default();
    let cfg = config(
        "periodic_analytic.v1",
        "linear_table.v1",
        "separation_arithmetic.v1",
    );
    let p = m2::plan(&cfg, &registry).unwrap();
    let item = input(5.0);
    let unrelated = registry
        .modules
        .iter()
        .copied()
        .find(|m| m.implementation == "relu_piecewise.v1")
        .unwrap();
    registry.modules.push(unrelated);
    assert!(m2::execute(&item, &p, &registry).is_ok());
    let used = registry
        .modules
        .iter()
        .copied()
        .find(|m| m.implementation == "linear_table.v1")
        .unwrap();
    registry.modules.push(used);
    assert_eq!(
        m2::execute(&item, &p, &registry).unwrap_err(),
        M2Error::StalePlan
    );
    assert_eq!(
        m2::plan(&cfg, &registry).unwrap_err(),
        M2Error::AmbiguousModule
    );
    registry
        .modules
        .retain(|m| m.implementation != "linear_table.v1");
    assert_eq!(
        m2::plan(&cfg, &registry).unwrap_err(),
        M2Error::UnknownModule
    );
}
