use ami::{
    a2::{Input, Template},
    memory::*,
};
const DEV: Space = Space::Development;
fn record() -> Record {
    serde_json::from_str(include_str!("../fixtures/r1-procedure.json")).unwrap()
}
#[test]
fn quarantine() {
    let mut s = Store::new(DEV, 2, 2048);
    let r = record();
    s.put(DEV, r.clone(), None).unwrap();
    for space in [
        Space::Calibration,
        Space::Regression,
        Space::Confirmatory,
        Space::Transfer,
    ] {
        assert!(matches!(
            s.retrieve(space, "joint", &r.scope, 1),
            Err(Status::Inaccessible)
        ));
        assert!(Store::restore(space, &s.snapshot()).is_err());
        assert!(s.put(space, r.clone(), None).is_err());
    }
    assert_eq!(s.put(DEV, r.clone(), None), Err(Status::Conflict));
    let mut other = r.scope.clone();
    other.units = "K".into();
    assert!(matches!(
        s.retrieve(DEV, "joint", &other, 2),
        Err(Status::Incompatible)
    ));
    for t in [0, 20] {
        assert!(matches!(
            s.retrieve(DEV, "joint", &r.scope, t),
            Err(Status::Stale)
        ));
    }
    let mut bytes = s.snapshot();
    bytes[0] ^= 2;
    assert!(Store::restore(DEV, &bytes).is_err());
    assert_eq!(s.expire(DEV, 20), Ok(1));
    assert_eq!(s.put(DEV, r, None), Err(Status::Stale));
}

#[test]
fn dependencies() {
    let mut s = Store::new(DEV, 3, 4000);
    let r = record();
    let a = s.put(DEV, r.clone(), None).unwrap();
    let mut dep = r.clone();
    dep.id = "dep".into();
    dep.dependencies.insert(r.id.clone(), a);
    let b = s.put(DEV, dep.clone(), None).unwrap();
    let mut tail = r.clone();
    tail.id = "tail".into();
    tail.dependencies.insert("dep".into(), b);
    s.put(DEV, tail, None).unwrap();
    let rev = s.put(DEV, r.clone(), Some(a)).unwrap();
    assert_eq!(s.stats()[0], 1);
    assert_eq!(s.put(DEV, dep, None), Err(Status::Stale));
    assert_eq!(s.put(DEV, r, Some(a)), Err(Status::Conflict));
    assert!(rev > b);
    s.delete(DEV, "joint").unwrap();
    let recovered = Store::restore(DEV, &s.snapshot()).unwrap();
    assert_eq!(recovered.stats(), [0, 0]);
    assert!(recovered.inspect(DEV, "joint").is_err());
}

#[test]
fn procedure_rebind() {
    let mut s = Store::new(DEV, 2, 2048);
    let r = record();
    s.put(DEV, r.clone(), None).unwrap();
    let Experience::Procedure { task } = s.retrieve(DEV, "joint", &r.scope, 3).unwrap().record.data
    else {
        panic!()
    };
    let mut input: Input = serde_json::from_str(include_str!("../fixtures/a2/panel.json")).unwrap();
    let plan = Template::new(&input, task).unwrap();
    let before = plan.bind(&input).unwrap().execute().unwrap();
    input.tokens[1].text = "B 19.0 C".into();
    let after = plan.bind(&input).unwrap().execute().unwrap();
    assert_ne!(before.answer, after.answer);
    input.tokens[1].source = "wrong".into();
    assert!(plan.bind(&input).is_err());
}
#[test]
fn repeated_evidence() {
    let mut s = Store::new(DEV, 1, 2048);
    let mut r = record();
    r.data = Experience::Percept {
        observation: "obs".into(),
        correlation: "session".into(),
        uncertainty_ppm: 30000,
    };
    let rev = s.put(DEV, r.clone(), None).unwrap();
    let a = s.retrieve(DEV, "joint", &r.scope, 1).unwrap();
    let b = s.retrieve(DEV, "joint", &r.scope, 2).unwrap();
    assert_eq!(a.record, b.record);
    assert!(!a.record.independent(&b.record));
    let mut changed = r.clone();
    changed.id = "other".into();
    assert_eq!(s.put(DEV, changed, None), Err(Status::Capacity));
    r.data = Experience::Percept {
        observation: "later".into(),
        correlation: "session".into(),
        uncertainty_ppm: 1000,
    };
    let old = s.inspect(DEV, "joint").unwrap();
    assert!(!old.record.independent(&r));
    s.put(DEV, r, Some(rev)).unwrap();
}
