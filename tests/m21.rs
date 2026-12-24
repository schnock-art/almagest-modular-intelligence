use ami::{
    Representation,
    m2::Decision,
    m21::{
        self, Config, Error, ExternalAngle, Frame, Input, Stage, TrustPolicy, Uncertainty,
        VectorInput,
    },
};

fn policy() -> TrustPolicy {
    TrustPolicy {
        accept_conditional_floating_point: true,
        accept_empirical: false,
        accept_external: true,
    }
}
fn config(stages: Vec<Stage>) -> Config {
    Config {
        budget: stages.len(),
        stages,
        threshold_deg: 10.0,
        max_uncertainty_deg: 4.0,
        trust: policy(),
    }
}
fn input(t: f64) -> Input {
    Input {
        timestamp: t,
        observation_id: "same".into(),
    }
}

#[test]
fn precision_bounds_and_bounded_fallback() {
    for n in [16, 32, 64, 128, 256] {
        let plan = m21::plan(&config(vec![Stage::Table(n)])).unwrap();
        let boundary = input(16.0_f64.next_down());
        assert!(m21::execute(&boundary, &plan).is_ok());
        for i in 0..3000 {
            let t = (i as f64 + 0.37) * 16.0 / 3000.0;
            let x = input(t);
            let result = m21::execute(&x, &plan).unwrap();
            let a = 180.0 + 90.0 * (std::f64::consts::PI * t / 8.0).sin();
            let b = 180.0 + 90.0 * (std::f64::consts::PI * (t + 4.0) / 8.0).sin();
            let distance = (a - b).abs();
            let attempt = result.attempts[0].unwrap();
            assert!((attempt.distance_deg - distance).abs() <= attempt.uncertainty_deg.unwrap());
            if result.decision != Decision::Abstain {
                assert_eq!(result.decision == Decision::Below, distance < 10.0);
            }
        }
    }
    let stages = vec![Stage::Table(16), Stage::Table(256), Stage::Analytic];
    let mut cfg = config(stages);
    cfg.max_uncertainty_deg = 0.00001;
    let p = m21::plan(&cfg).unwrap();
    let x = input(2.0);
    let result = m21::execute(&x, &p).unwrap();
    assert_eq!(result.attempts_used, 3);
    assert_eq!(result.decision, Decision::Below);
    assert_eq!(
        result.sources()[0].representation(),
        Representation::LongitudeDegreesV1
    );
    cfg.budget = 2;
    let p = m21::plan(&cfg).unwrap();
    let result = m21::execute(&x, &p).unwrap();
    assert_eq!(result.decision, Decision::Abstain);
    assert!(result.budget_exhausted);
    for stages in [
        vec![Stage::Table(16), Stage::Table(16)],
        vec![Stage::Table(64), Stage::Table(16)],
        vec![Stage::Analytic, Stage::Table(16)],
        vec![Stage::Table(17)],
    ] {
        assert!(matches!(
            m21::plan(&config(stages)),
            Err(Error::InvalidPlan)
        ));
    }
}

#[test]
fn scalar_batch_and_identity_validation() {
    let p = m21::plan(&config(vec![
        Stage::Table(16),
        Stage::Table(256),
        Stage::Analytic,
    ]))
    .unwrap();
    let inputs = vec![
        input(0.0),
        input(2.0),
        input(16.0),
        input(-1.0),
        input(f64::NAN),
    ];
    let mut output = vec![None; inputs.len()];
    m21::execute_batch(&inputs, &p, &mut output).unwrap();
    for (item, result) in inputs.iter().zip(output) {
        assert_eq!(
            serde_json::to_value(m21::execute(item, &p)).unwrap(),
            serde_json::to_value(result.unwrap()).unwrap()
        );
    }
    let mut short = vec![None];
    assert_eq!(
        m21::execute_batch(&inputs, &p, &mut short),
        Err(Error::OutputLength)
    );
    assert!(short[0].is_none());
    let a = input(1.0);
    let b = input(2.0);
    let a = m21::execute(&a, &p).unwrap();
    let b = m21::execute(&b, &p).unwrap();
    assert_eq!(
        m21::evaluate_trusted(&a.sources()[0], &b.sources()[1], 10.0, 4.0, policy()).unwrap_err(),
        Error::IncompatibleContract
    );
    let varied: Vec<_> = (0..2048)
        .map(|i| input(((i * 797 % 2048) as f64 + 0.37) * 16.0 / 2048.0))
        .collect();
    let mut batch = vec![None; varied.len()];
    m21::execute_batch(&varied, &p, &mut batch).unwrap();
    for (sample, actual) in varied.iter().zip(batch) {
        let expected = m21::execute(sample, &p).unwrap();
        let actual = actual.unwrap().unwrap();
        assert_eq!(actual.decision, expected.decision);
        assert_eq!(actual.attempts_used, expected.attempts_used);
        assert_eq!(
            actual.attempts[actual.attempts_used - 1]
                .unwrap()
                .distance_deg,
            expected.attempts[expected.attempts_used - 1]
                .unwrap()
                .distance_deg
        );
    }
}

#[test]
fn unknown_empirical_external_and_cross_domain_policies() {
    let angle = |value, uncertainty| ExternalAngle {
        representation: Representation::CartesianOrientationDegreesV1,
        frame: Frame::CartesianXyCcwFromPositiveX,
        observation_id: "id",
        timestamp: None,
        value_deg: value,
        uncertainty,
        provenance: "sensor",
    };
    let unknown = angle(359.0, Uncertainty::Unknown);
    let known = angle(
        1.0,
        Uncertainty::AnalyticBound {
            degrees: 0.01,
            floating_point_allowance: 0.0,
        },
    );
    assert_eq!(
        m21::evaluate_external(&unknown, &known, 3.0, 1.0, policy())
            .unwrap()
            .decision,
        Decision::Abstain
    );
    let empirical = angle(359.0, Uncertainty::EmpiricalEstimate { degrees: 0.01 });
    assert_eq!(
        m21::evaluate_external(&empirical, &known, 3.0, 1.0, policy())
            .unwrap()
            .decision,
        Decision::Abstain
    );
    let mut allowed = policy();
    allowed.accept_empirical = true;
    assert_eq!(
        m21::evaluate_external(&empirical, &known, 3.0, 1.0, allowed)
            .unwrap()
            .decision,
        Decision::Below
    );
    allowed.accept_external = false;
    assert_eq!(
        m21::evaluate_external(&empirical, &known, 3.0, 1.0, allowed)
            .unwrap()
            .decision,
        Decision::Abstain
    );
    let p = m21::plan(&config(vec![Stage::Analytic])).unwrap();
    let sample = input(2.0);
    let longitude = m21::execute(&sample, &p).unwrap();
    let vector = VectorInput {
        x: 1.0,
        y: 0.0,
        frame: Frame::CartesianXyCcwFromPositiveX,
        observation_id: "same".into(),
        timestamp: None,
        direction_uncertainty: Uncertainty::AnalyticBound {
            degrees: 0.0,
            floating_point_allowance: 0.0,
        },
    };
    let direction = m21::orientation(&vector).unwrap();
    assert_eq!(
        m21::evaluate_trusted(&longitude.sources()[0], &direction, 3.0, 1.0, policy()).unwrap_err(),
        Error::IncompatibleContract
    );
    let mut reject = policy();
    reject.accept_conditional_floating_point = false;
    assert_eq!(
        m21::evaluate_trusted(
            &longitude.sources()[0],
            &longitude.sources()[1],
            10.0,
            4.0,
            reject
        )
        .unwrap()
        .decision,
        Decision::Abstain
    );
}

#[test]
fn vectors_wrap_zero_and_fov_boundaries() {
    let v = VectorInput {
        x: 1.0,
        y: -0.01,
        frame: Frame::CartesianXyCcwFromPositiveX,
        observation_id: "id".into(),
        timestamp: None,
        direction_uncertainty: Uncertainty::AnalyticBound {
            degrees: 0.0,
            floating_point_allowance: 0.0,
        },
    };
    assert!(m21::orientation(&v).unwrap().value_deg() > 359.0);
    assert_eq!(
        m21::field_of_view(&v, 0.0, 1.0, 0.001, policy())
            .unwrap()
            .decision,
        Decision::Below
    );
    let zero = VectorInput {
        x: 0.0,
        y: 0.0,
        ..v.clone()
    };
    assert_eq!(m21::orientation(&zero).unwrap_err(), Error::InvalidVector);
    let bad = VectorInput {
        x: f64::NAN,
        ..v.clone()
    };
    assert_eq!(m21::orientation(&bad).unwrap_err(), Error::InvalidVector);
    let unknown = VectorInput {
        direction_uncertainty: Uncertainty::Unknown,
        ..v.clone()
    };
    assert_eq!(
        m21::field_of_view(&unknown, 0.0, 1.0, 0.001, policy())
            .unwrap()
            .decision,
        Decision::Abstain
    );
    let invalid = VectorInput {
        direction_uncertainty: Uncertainty::EmpiricalEstimate { degrees: -1e-10 },
        ..v.clone()
    };
    assert_eq!(m21::orientation(&invalid).unwrap_err(), Error::InvalidValue);
    let edge = VectorInput {
        x: 1.0,
        y: 0.0,
        ..v.clone()
    };
    assert_eq!(
        m21::field_of_view(&edge, 0.0, 0.0, 0.001, policy())
            .unwrap()
            .decision,
        Decision::Abstain
    );
    let mut p = policy();
    p.accept_external = false;
    assert_eq!(
        m21::field_of_view(&v, 0.0, 1.0, 0.001, p).unwrap().decision,
        Decision::Abstain
    );
    let pair = m21::synthetic_vectors(4.0, "id").unwrap();
    let a = m21::orientation(&pair[0]).unwrap();
    let b = m21::orientation(&pair[1]).unwrap();
    let distance = m21::evaluate_trusted(&a, &b, 30.0, 0.001, policy()).unwrap();
    assert!((distance.distance_deg - 22.5).abs() < 1e-10);
    assert_eq!(distance.decision, Decision::Below);
    let mut later = pair[1].clone();
    later.timestamp = Some(5.0);
    let later_orientation = m21::orientation(&later).unwrap();
    assert_eq!(
        m21::evaluate_trusted(&a, &later_orientation, 30.0, 0.001, policy()).unwrap_err(),
        Error::IncompatibleContract
    );
    let scaled = m21::synthetic_vectors_with_radii(4.0, "id", [0.3, 2.0]).unwrap();
    let c = m21::orientation(&scaled[0]).unwrap();
    let d = m21::orientation(&scaled[1]).unwrap();
    assert!(
        (m21::evaluate_trusted(&c, &d, 30.0, 0.001, policy())
            .unwrap()
            .distance_deg
            - 22.5)
            .abs()
            < 1e-10
    );
    assert!(m21::synthetic_vectors_with_radii(4.0, "id", [0.0, 1.0]).is_err());
    let varied = m21::synthetic_vectors_at_phases(4.0, "id", [0.0, 4.0], [0.3, 2.0]).unwrap();
    let a = m21::orientation(&varied[0]).unwrap();
    let b = m21::orientation(&varied[1]).unwrap();
    assert!(
        (m21::evaluate_trusted(&a, &b, 100.0, 0.001, policy())
            .unwrap()
            .distance_deg
            - 90.0)
            .abs()
            < 1e-10
    );
}
