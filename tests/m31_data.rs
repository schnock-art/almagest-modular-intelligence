use ami::{
    m3::{self, RadiusMode, Split},
    m31_data::{self, Role},
};

#[test]
fn scoped_generator_matches_frozen_training_and_excludes_forbidden_groups() {
    for mode in [RadiusMode::Fixed, RadiusMode::Variable] {
        let frozen = m3::generate_development(Split::Train, mode).unwrap();
        let restricted = m31_data::scenes(Role::Train, mode);
        assert_eq!(
            serde_json::to_value(frozen).unwrap(),
            serde_json::to_value(restricted).unwrap()
        );
        for role in [
            Role::EarlyStopping,
            Role::Tuning,
            Role::Calibration,
            Role::Selection,
        ] {
            let scenes = m31_data::scenes(role, mode);
            assert_eq!(scenes.len(), 160);
            for s in scenes {
                assert_eq!(m31_data::role_for(s.group_id), Some(role));
                assert!(matches!(s.group_id % 10, 6 | 7));
                assert_ne!((s.group_id / 10) % 5, 4);
            }
        }
    }
    for g in 0..1000 {
        if g % 10 >= 8 || (matches!(g % 10, 6 | 7) && (g / 10) % 5 == 4) {
            assert_eq!(m31_data::role_for(g), None);
        }
    }
}
