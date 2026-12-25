use ami::{
    m2::Decision,
    m3::{self, ReceiverInput},
};

#[test]
fn ten_degree_receiver_cannot_emit_below_with_large_learned_allowance() {
    for i in 0..=18_000 {
        let angle = (i as f64 / 100.0).to_radians();
        let features = ReceiverInput {
            cos_sin: [[1.0, 0.0], [angle.cos(), angle.sin()]],
            angle_uncertainty_deg: [23.060, 6.605],
        };
        assert_ne!(m3::receiver(&features), Some(Decision::Below));
    }
    let far = ReceiverInput {
        cos_sin: [[1.0, 0.0], [-1.0, 0.0]],
        angle_uncertainty_deg: [23.060, 6.605],
    };
    assert_eq!(m3::receiver(&far), Some(Decision::AtOrAbove));
    for i in 0..=18_000 {
        let angle = (i as f64 / 100.0).to_radians();
        let features = ReceiverInput {
            cos_sin: [[1.0, 0.0], [angle.cos(), angle.sin()]],
            angle_uncertainty_deg: [100.0, 71.0],
        };
        assert_eq!(m3::receiver(&features), Some(Decision::Abstain));
    }
}
