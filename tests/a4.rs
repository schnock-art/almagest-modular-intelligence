use ami::{
    abstraction::{Episode, Input, Origin, catalogue, discover},
    semantic::Index,
};
fn episodes() -> Vec<Episode> {
    (0..36)
        .map(|i| {
            let v = [i / 9 % 3, i / 3 % 3, i % 3];
            Episode {
                input: Input {
                    id: format!("e{i}"),
                    values: v,
                    slots: [0, 1, 2],
                    units: std::array::from_fn(|_| "count".into()),
                    frames: [1; 3],
                    revision: 1,
                    scope: "ordinal".into(),
                },
                root: format!("r{i}"),
                origin: Origin::Observed,
                check: i >= 27,
                outcome: v[0] == v[1],
            }
        })
        .collect()
}
#[test]
fn no_self_confirmation() {
    let mut rows = episodes();
    for r in &mut rows[27..] {
        r.origin = Origin::Prediction
    }
    let r = discover(&catalogue(), &rows, false).unwrap();
    assert_eq!(r.excluded.len(), 9);
    assert!(Index::build("one", &rows).is_err());
    for r in &mut rows[27..] {
        r.origin = Origin::Observed;
        r.root = "r0".into()
    }
    assert!(Index::build("one", &rows).is_err());
}
#[test]
fn linked_scope() {
    let rows = episodes();
    let mut index = Index::build("one", &rows).unwrap();
    let q = &rows[0].input;
    assert!(index.apply("two", q).is_err());
    assert_eq!(index.apply("one", q), Ok(true));
    assert_eq!(index.revoke("e28"), Ok(2));
    assert!(index.apply("one", q).is_err());
}
#[test]
fn validation_cannot_train() {
    let mut rows = episodes();
    let old = discover(&catalogue(), &rows, false).unwrap();
    rows[27].outcome = !rows[27].outcome;
    let r = discover(&catalogue(), &rows, false).unwrap();
    assert_eq!(old.candidate, r.candidate);
    assert_eq!(r.contradictions, ["e27"]);
    assert!(Index::build("one", &rows).is_err());
}
#[test]
fn extrapolation_is_not_proof() {
    let mut rows = episodes();
    for e in &mut rows {
        e.outcome = e.input.values[0] < e.input.values[1]
    }
    let index = Index::build("positive", &rows).unwrap();
    let mut q = rows[0].input.clone();
    q.values = [-3, -1, 0];
    assert_eq!(index.apply("positive", &q), Ok(true));
    // A separate square-based relation agrees on nonnegative observations only.
    assert!(q.values[0].pow(2) > q.values[1].pow(2));
    q.scope = "squared_norm".into();
    assert!(index.apply("positive", &q).is_err());
}
