use ami::{
    m2::Decision,
    m3::{IndexedAdapter, Observation},
    m31_model::{Artifact, FROZEN_PROTOCOL, Family, Layer, Objective, SCHEMA, Wrapper},
    m311,
};

#[test]
fn optimized_matches_frozen_with_fallback_and_invalid_boundaries() {
    let model = Artifact {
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
    };
    let bound = model.bind().unwrap();
    let idx = IndexedAdapter::default();
    let w = Wrapper {
        calibration_deg: [0.01, 0.02],
        training_norm_min: [0.5; 2],
        training_norm_max: [2.0; 2],
    };
    let sources = [
        Observation {
            xy_px: [[1.0, 0.0], [0.99, 0.1]],
            error_radius_px: [0.0, 0.01],
        },
        Observation {
            xy_px: [[4.0, 0.0], [1.0, 0.0]],
            error_radius_px: [0.1, 0.0],
        },
        Observation {
            xy_px: [[0.0, 0.0], [1.0, 0.0]],
            error_radius_px: [0.0; 2],
        },
        Observation {
            xy_px: [[1e-9, 0.0], [1.0, 0.0]],
            error_radius_px: [0.0; 2],
        },
        Observation {
            xy_px: [[1.0, 0.0], [1.0, 0.0]],
            error_radius_px: [1.0, 0.0],
        },
    ];
    for source in sources {
        for input in [[1.0, 0.0, 0.99, 0.1], [0.0; 4], [f64::NAN, 0.0, 1.0, 0.0]] {
            for protected in [false, true] {
                let frozen = w.run(&bound, input, &source, &idx, protected);
                let reference = m311::run(&w, &bound, input, &source, &idx, protected, true);
                let optimized = m311::run(&w, &bound, input, &source, &idx, protected, false);
                assert_eq!(
                    (frozen.decision, frozen.fallback),
                    (reference.outcome.decision, reference.outcome.fallback)
                );
                assert_eq!(
                    (frozen.decision, frozen.fallback),
                    (optimized.outcome.decision, optimized.outcome.fallback)
                );
                match (reference.features, optimized.features) {
                    (Some(a), Some(b)) => {
                        assert_eq!(a.cos_sin, b.cos_sin);
                        assert_eq!(a.angle_uncertainty_deg, b.angle_uncertainty_deg);
                    }
                    (None, None) => (),
                    _ => panic!("different receiver input"),
                }
            }
        }
    }
    assert_eq!(
        w.run(&bound, [0.0; 4], &sources[0], &idx, false).decision,
        Decision::Abstain
    );
}
