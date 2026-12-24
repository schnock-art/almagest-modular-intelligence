use ami::{
    m2::Decision,
    m3::{self, IndexedAdapter, InputMode, Observation, RadiusMode, Split},
    m301::{self, Control, Error, Transform},
};

const TRANSFORMS: [Transform; 4] = [
    Transform::Identity,
    Transform::IndependentRotations,
    Transform::LinearMix,
    Transform::NonlinearShear,
];
#[test]
fn roundtrip_boundaries_and_candidate_isolation() {
    for obs in [
        Observation {
            xy_px: [[256.0, -256.0], [-256.0, 256.0]],
            error_radius_px: [0.5, 1.0],
        },
        Observation {
            xy_px: [[0.0, 1e-12], [-1e-10, 0.0]],
            error_radius_px: [0.0, 0.0],
        },
        Observation {
            xy_px: [[31.5, -7.25], [3.0, 18.0]],
            error_radius_px: [0.1, 0.2],
        },
    ] {
        for transform in TRANSFORMS {
            let encoded = m301::encode(&obs, transform).unwrap();
            let json = serde_json::to_value(encoded.candidate()).unwrap();
            assert_eq!(json.as_object().unwrap().len(), 1);
            assert!(json.get("values").is_some());
            let decoded = m301::inverse(&encoded, transform).unwrap();
            for p in 0..2 {
                for k in 0..2 {
                    assert!((decoded.xy_px[p][k] - obs.xy_px[p][k]).abs() < 1e-10);
                }
            }
            assert!(decoded.error_radius_px[0] >= obs.error_radius_px[0]);
        }
    }
    let invalid = Observation {
        xy_px: [[257.0, 0.0], [1.0, 1.0]],
        error_radius_px: [0.0, 0.0],
    };
    assert_eq!(
        m301::encode(&invalid, Transform::Identity).unwrap_err(),
        Error::InvalidInput
    );
    for error in [-1.0, f64::NAN, 256.0_f64.next_up()] {
        let invalid = Observation {
            xy_px: [[1.0, 0.0], [1.0, 0.0]],
            error_radius_px: [error, 0.0],
        };
        assert_eq!(
            m301::encode(&invalid, Transform::NonlinearShear).unwrap_err(),
            Error::InvalidInput
        );
    }
    let input = Observation {
        xy_px: [[1.0, 0.0], [1.0, 0.0]],
        error_radius_px: [0.0, 0.0],
    };
    let encoded = m301::encode(&input, Transform::LinearMix).unwrap();
    assert_eq!(
        m301::inverse(&encoded, Transform::Identity).unwrap_err(),
        Error::WrongRepresentation
    );
    let mut changed = input;
    changed.xy_px[0][0] = 2.0;
    assert_eq!(
        m301::evaluate(
            &changed,
            &encoded,
            Control::KnownInverse,
            &IndexedAdapter::default()
        )
        .decision,
        Decision::Abstain
    );
    assert_eq!(
        m301::evaluate(
            &changed,
            &encoded,
            Control::Constant,
            &IndexedAdapter::default()
        )
        .decision,
        Decision::Abstain
    );
}

#[test]
fn identity_shortcut_and_invertible_controls() {
    let index = IndexedAdapter::default();
    let scenes = m3::generate_development(Split::Train, RadiusMode::Variable).unwrap();
    let mut mismatch = [0usize; 4];
    let mut comparable = [0usize; 4];
    for scene in &scenes {
        let source = m3::source(scene, InputMode::Continuous);
        for (i, transform) in TRANSFORMS.into_iter().enumerate() {
            let encoded = m301::encode(&source, transform).unwrap();
            let teacher = m301::evaluate(&source, &encoded, Control::SourceNormalization, &index);
            let original = m3::run(&source, m3::Route::Normalize, &index);
            assert_eq!(teacher.decision, original);
            let inverse = m301::evaluate(&source, &encoded, Control::KnownInverse, &index);
            if let (Some(a), Some(b)) = (teacher.normalized, inverse.normalized) {
                for p in 0..2 {
                    for k in 0..2 {
                        assert!((a.cos_sin[p][k] - b.cos_sin[p][k]).abs() < 1e-9);
                    }
                }
            }
            let passthrough =
                m301::evaluate(&source, &encoded, Control::IdentityPassthrough, &index);
            let uncorrected = m301::evaluate(&source, &encoded, Control::Uncorrected, &index);
            assert_eq!(passthrough.decision, uncorrected.decision);
            if transform == Transform::Identity {
                assert_eq!(uncorrected.decision, original);
            }
            if let (Some(mut a), Some(mut b)) = (teacher.normalized, uncorrected.normalized) {
                a.angle_uncertainty_deg = [0.0; 2];
                b.angle_uncertainty_deg = [0.0; 2];
                let x = m3::receiver(&a).unwrap();
                let y = m3::receiver(&b).unwrap();
                if x != Decision::Abstain && y != Decision::Abstain {
                    comparable[i] += 1;
                    if x != y {
                        mismatch[i] += 1;
                    }
                }
            }
        }
    }
    assert_eq!(mismatch[0], 0);
    for i in 1..4 {
        assert!(
            comparable[i] > 1000 && mismatch[i] > 10,
            "transform {i} mismatches {}",
            mismatch[i]
        );
    }
}

#[test]
fn collisions_remain_collisions_after_every_transform() {
    let scenes = m3::generate_development(Split::Train, RadiusMode::Fixed).unwrap();
    let a = scenes
        .iter()
        .find(|s| s.group_id == 0 && s.variant == 1)
        .unwrap();
    let b = scenes
        .iter()
        .find(|s| s.group_id == 0 && s.variant == 2)
        .unwrap();
    for t in TRANSFORMS {
        let x = m301::encode(&m3::source(a, InputMode::Quantized), t).unwrap();
        let y = m301::encode(&m3::source(b, InputMode::Quantized), t).unwrap();
        assert_eq!(x.candidate().values, y.candidate().values);
    }
}

#[test]
fn batch_matches_scalar_and_rejects_mismatched_buffers() {
    let index = IndexedAdapter::default();
    let scenes = m3::generate_development(Split::Train, RadiusMode::Fixed).unwrap();
    let source: Vec<_> = scenes
        .iter()
        .take(100)
        .map(|s| m3::source(s, InputMode::Quantized))
        .collect();
    for t in TRANSFORMS {
        let encoded: Vec<_> = source.iter().map(|s| m301::encode(s, t).unwrap()).collect();
        for control in [
            Control::IdentityPassthrough,
            Control::Uncorrected,
            Control::SourceNormalization,
            Control::KnownInverse,
            Control::IndexedInverse,
            Control::Constant,
        ] {
            let initial = m301::evaluate(&source[0], &encoded[0], control, &index);
            let mut out = vec![initial; source.len()];
            m301::evaluate_batch(&source, &encoded, control, &index, &mut out).unwrap();
            for ((s, e), actual) in source.iter().zip(&encoded).zip(&out) {
                let expected = m301::evaluate(s, e, control, &index);
                assert_eq!(actual.decision, expected.decision);
                assert_eq!(actual.raw_features, expected.raw_features);
            }
            let mut short = [initial];
            assert_eq!(
                m301::evaluate_batch(&source, &encoded, control, &index, &mut short),
                Err(Error::InvalidInput)
            );
            assert_eq!(short[0].decision, initial.decision);
        }
    }
}
