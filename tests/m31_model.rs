use ami::m31_model::{Artifact, Error, FROZEN_PROTOCOL, Family, Layer, Objective, SCHEMA};
fn linear() -> Artifact {
    Artifact {
        schema: SCHEMA.into(),
        protocol_commit: FROZEN_PROTOCOL.into(),
        family: Family::Linear,
        objective: Objective::Cartesian,
        layers: vec![Layer {
            input: 4,
            output: 4,
            weights: (0..16)
                .map(|i| if i % 5 == 0 { 1.0 } else { 0.0 })
                .collect(),
            bias: vec![0.0; 4],
        }],
    }
}
#[test]
fn bounded_models_check_shapes_and_batch() {
    let mut a = linear();
    assert_eq!(a.infer([1.0, 2.0, 3.0, 4.0]).unwrap(), [1.0, 2.0, 3.0, 4.0]);
    let inputs = [[1.0, 2.0, 3.0, 4.0], [0.0, -1.0, 3.0, 8.0]];
    let mut out = [Err(Error::InvalidInput); 2];
    a.infer_batch(&inputs, &mut out).unwrap();
    assert_eq!(out[1].unwrap(), inputs[1]);
    a.layers[0].weights.pop();
    assert_eq!(a.validate(), Err(Error::InvalidArtifact));
}
#[test]
fn neural_relu_and_finite_validation() {
    let layer = |i, o| Layer {
        input: i,
        output: o,
        weights: vec![0.0; i * o],
        bias: vec![1.0; o],
    };
    let a = Artifact {
        schema: SCHEMA.into(),
        protocol_commit: FROZEN_PROTOCOL.into(),
        family: Family::Relu64x2,
        objective: Objective::Direction,
        layers: vec![layer(4, 64), layer(64, 64), layer(64, 4)],
    };
    assert_eq!(a.parameter_count(), 4740);
    assert_eq!(a.infer([0.0; 4]).unwrap(), [1.0; 4]);
    assert_eq!(a.infer([f64::NAN, 0.0, 0.0, 0.0]), Err(Error::InvalidInput));
    let mut overflow = a.clone();
    overflow.layers[0].weights[0] = 2.0;
    overflow.layers[0].weights[64] = -2.0;
    assert_eq!(
        overflow.infer([f64::MAX, f64::MAX, 0.0, 0.0]),
        Err(Error::InvalidInput)
    );
}

#[test]
fn wrapper_preserves_abstention_fallback_and_batch() {
    use ami::{
        m2::Decision,
        m3::{IndexedAdapter, Observation},
        m31_model::{Outcome, Wrapper},
    };
    let model = linear();
    let bound = model.bind().unwrap();
    let index = IndexedAdapter::default();
    let wrapper = Wrapper {
        calibration_deg: [0.0; 2],
        training_norm_min: [0.5; 2],
        training_norm_max: [2.0; 2],
    };
    let source = Observation {
        xy_px: [[1.0, 0.0], [1.0, 0.0]],
        error_radius_px: [0.0; 2],
    };
    let good = wrapper.run(&bound, [1.0, 0.0, 1.0, 0.0], &source, &index, true);
    assert_eq!(good.decision, Decision::Below);
    assert!(!good.fallback);
    let fallback = wrapper.run(&bound, [0.0; 4], &source, &index, true);
    assert_eq!(fallback.decision, Decision::Below);
    assert!(fallback.fallback);
    assert_eq!(
        wrapper
            .run(&bound, [0.0; 4], &source, &index, false)
            .decision,
        Decision::Abstain
    );
    let invalid = Observation {
        xy_px: [[0.0, 0.0], [1.0, 0.0]],
        ..source
    };
    assert_eq!(
        wrapper
            .run(&bound, [1.0, 0.0, 1.0, 0.0], &invalid, &index, true)
            .decision,
        Decision::Abstain
    );
    let observations = [(source, [1.0, 0.0, 1.0, 0.0]), (source, [0.0; 4])];
    let mut out = [Outcome {
        decision: Decision::Abstain,
        fallback: false,
    }; 2];
    wrapper
        .run_batch(&bound, &observations, &index, true, &mut out)
        .unwrap();
    assert_eq!(out[0].decision, good.decision);
    assert_eq!(out[1].fallback, fallback.fallback);
    assert_eq!(
        wrapper.run_batch(&bound, &observations, &index, true, &mut out[..1]),
        Err(Error::OutputLength)
    );
}
