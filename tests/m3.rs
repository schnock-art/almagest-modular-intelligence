use ami::{
    m2::Decision,
    m3::{self, InputMode, Observation, RadiusMode, Route, Split},
};
use std::collections::HashSet;

#[test]
fn deterministic_grouped_development_and_reserved_sets() {
    let train = m3::generate_development(Split::Train, RadiusMode::Variable).unwrap();
    // M3.1 must not materialize the post-selection audit role.
    let validation: Vec<_> = [
        ami::m31_data::Role::EarlyStopping,
        ami::m31_data::Role::Tuning,
        ami::m31_data::Role::Calibration,
        ami::m31_data::Role::Selection,
    ]
    .into_iter()
    .flat_map(|role| ami::m31_data::scenes(role, RadiusMode::Variable))
    .collect();
    assert_eq!(train.len(), 2400);
    assert_eq!(validation.len(), 640);
    let again = m3::generate_development(Split::Train, RadiusMode::Variable).unwrap();
    assert_eq!(
        serde_json::to_value(&train).unwrap(),
        serde_json::to_value(&again).unwrap()
    );
    let train_groups: HashSet<_> = train.iter().map(|s| s.group_id).collect();
    assert!(
        validation
            .iter()
            .all(|s| !train_groups.contains(&s.group_id))
    );
    assert!(m3::generate_development(Split::HeldOut, RadiusMode::Fixed).is_err());
    assert!(m3::generate_development(Split::Shift, RadiusMode::Variable).is_err());
    let labelled: Vec<_> = train.iter().filter_map(|s| s.label_below_10_deg).collect();
    let positive = labelled.iter().filter(|x| **x).count();
    assert!(positive > labelled.len() * 2 / 5 && positive < labelled.len() * 3 / 5);
    let bins: HashSet<_> = train
        .iter()
        .filter(|s| s.variant == 0)
        .map(|s| ((s.angle_rad[0] - s.angle_rad[1]).abs().to_degrees() as u32) / 10)
        .collect();
    assert!(bins.len() > 20, "separation must vary, not be constant");
    assert!(train.iter().any(|s| s.radius_px.contains(&0.0)));
    assert!(train.iter().any(|s| s.radius_px.contains(&1e-12)));
    assert!(
        train.iter().any(|s| s.resolution_px == 128)
            && train.iter().any(|s| s.resolution_px == 256)
    );
    for scene in &train {
        for input_mode in [InputMode::Continuous, InputMode::Quantized] {
            let obs = m3::source(scene, input_mode);
            for i in 0..2 {
                let actual = [
                    scene.radius_px[i] * scene.angle_rad[i].cos(),
                    scene.radius_px[i] * scene.angle_rad[i].sin(),
                ];
                let error = (obs.xy_px[i][0] - actual[0]).hypot(obs.xy_px[i][1] - actual[1]);
                assert!(error <= obs.error_radius_px[i] + 1e-13);
            }
        }
    }
}

#[test]
fn rounding_collisions_with_conflicting_labels_abstain() {
    let train = m3::generate_development(Split::Train, RadiusMode::Fixed).unwrap();
    let a = train
        .iter()
        .find(|s| s.group_id == 0 && s.variant == 1)
        .unwrap();
    let b = train
        .iter()
        .find(|s| s.group_id == 0 && s.variant == 2)
        .unwrap();
    let aobs = m3::source(a, InputMode::Quantized);
    let bobs = m3::source(b, InputMode::Quantized);
    assert_eq!(aobs.xy_px, bobs.xy_px);
    assert_eq!(aobs.xy_px, [[32.0, 0.0], [32.0, 6.0]]);
    assert_eq!(a.label_below_10_deg, Some(true));
    assert_eq!(b.label_below_10_deg, Some(false));
    let index = m3::IndexedAdapter::default();
    for route in [Route::Atan2, Route::Normalize, Route::Indexed] {
        assert_eq!(m3::run(&aobs, route, &index), Decision::Abstain);
    }
    assert_ne!(
        m3::source(a, InputMode::Continuous).xy_px,
        m3::source(b, InputMode::Continuous).xy_px
    );
}

#[test]
fn scalar_batch_routes_and_minimum_norm() {
    let index = m3::IndexedAdapter::default();
    for radius in [0.0, 1e-300, 1e-12] {
        let input = Observation {
            xy_px: [[radius, 0.0], [1.0, 0.0]],
            error_radius_px: [0.0, 0.0],
        };
        for route in [Route::Atan2, Route::Normalize, Route::Indexed] {
            assert_eq!(m3::run(&input, route, &index), Decision::Abstain);
        }
    }
    let min_input = Observation {
        xy_px: [[m3::MIN_NORM_PX, 0.0], [1.0, 0.0]],
        error_radius_px: [0.0, 0.0],
    };
    assert_eq!(
        m3::run(&min_input, Route::Normalize, &index),
        Decision::Below
    );
    let below = Observation {
        xy_px: [[m3::MIN_NORM_PX.next_down(), 0.0], [1.0, 0.0]],
        error_radius_px: [0.0, 0.0],
    };
    assert_eq!(m3::run(&below, Route::Normalize, &index), Decision::Abstain);
    let input = Observation {
        xy_px: [[1.0, 0.0], [0.0, 1.0]],
        error_radius_px: [1.0, 0.0],
    };
    assert_eq!(m3::run(&input, Route::Normalize, &index), Decision::Abstain);
    let invalid = Observation {
        xy_px: [[f64::NAN, 0.0], [1.0, 0.0]],
        error_radius_px: [0.0, 0.0],
    };
    assert_eq!(
        m3::run(&invalid, Route::Normalize, &index),
        Decision::Abstain
    );
    let a = 10.0_f64.to_radians();
    let boundary = Observation {
        xy_px: [[1.0, 0.0], [a.cos(), a.sin()]],
        error_radius_px: [0.0, 0.0],
    };
    assert_eq!(
        m3::run(&boundary, Route::Normalize, &index),
        Decision::Abstain
    );
    let angles = [359.0_f64.to_radians(), 1.0_f64.to_radians()];
    let input = Observation {
        xy_px: angles.map(|a| [a.cos(), a.sin()]),
        error_radius_px: [0.0, 0.0],
    };
    for route in [Route::Atan2, Route::Normalize, Route::Indexed] {
        assert_eq!(m3::run(&input, route, &index), Decision::Below);
    }
    let scenes = ami::m31_data::scenes(ami::m31_data::Role::Selection, RadiusMode::Variable);
    let inputs: Vec<_> = scenes
        .iter()
        .map(|s| m3::source(s, InputMode::Quantized))
        .collect();
    for route in [
        Route::Atan2,
        Route::Normalize,
        Route::Indexed,
        Route::AlwaysAbove,
    ] {
        let mut out = vec![Decision::Abstain; inputs.len()];
        m3::run_batch(&inputs, route, &index, &mut out).unwrap();
        assert!(
            inputs
                .iter()
                .zip(out)
                .all(|(i, o)| m3::run(i, route, &index) == o)
        );
    }
}

#[test]
fn custom_scene_controls_recompute_ground_truth() {
    let spec = m3::SceneSpec {
        group_id: 12,
        variant: 0,
        observation_id: "custom".into(),
        resolution_px: 128,
        origin_px: [50.0, 70.0],
        angle_rad: [1.0, 1.0 + 9.95_f64.to_radians()],
        radius_px: [10.0, 20.0],
        noise_px: [[0.1, -0.1], [0.0, 0.0]],
        noise_bound_per_axis_px: 0.1,
        quantization_px: 0.5,
    };
    let scene = m3::scene_from_spec(spec.clone()).unwrap();
    assert_eq!(scene.label_below_10_deg, Some(true));
    let mut changed = spec.clone();
    changed.angle_rad[1] = 1.0 + 10.05_f64.to_radians();
    changed.resolution_px = 256;
    changed.quantization_px = 2.0;
    assert_eq!(
        m3::scene_from_spec(changed).unwrap().label_below_10_deg,
        Some(false)
    );
    let mut bad = spec;
    bad.noise_px[0][0] = 0.2;
    assert!(m3::scene_from_spec(bad).is_err());
}

#[test]
fn out_of_distribution_diagnostic_without_opening_shift_split() {
    let spec = m3::SceneSpec {
        group_id: 1,
        variant: 0,
        observation_id: "diagnostic-ood".into(),
        resolution_px: 512,
        origin_px: [256.0, 256.0],
        angle_rad: [0.0, 30.0_f64.to_radians()],
        radius_px: [96.0, 128.0],
        noise_px: [[0.0, 0.0], [0.0, 0.0]],
        noise_bound_per_axis_px: 0.0,
        quantization_px: 4.0,
    };
    let scene = m3::scene_from_spec(spec).unwrap();
    assert_eq!(scene.label_below_10_deg, Some(false));
    let obs = m3::source(&scene, InputMode::Quantized);
    assert_eq!(
        m3::run(&obs, Route::Normalize, &m3::IndexedAdapter::default()),
        Decision::AtOrAbove
    );
    assert!(m3::generate_development(Split::Shift, RadiusMode::Variable).is_err());
}
