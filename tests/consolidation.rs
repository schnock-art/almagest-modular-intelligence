use ami::{
    consolidation::{Step::*, *},
    m32::{Domain, Request, Task},
    shortcut::{Op::*, execute},
};

fn task() -> Task {
    Task {
        threshold: 90,
        request: Request::Both,
        domain: Domain::A,
        budget: None,
        mandatory: false,
        max_error: None,
        fallback: false,
    }
}
#[test]
fn dependencies_cannot_form_cycles_or_silently_change() {
    let mut r = Registry::default();
    let c = Contract::default();
    let a = r.register(c, vec![Primitive(A(7))], false).unwrap();
    let b = r.register(c, vec![Call(a), Primitive(M)], true).unwrap();
    let h = r.register(c, vec![Call(b), Call(b)], true).unwrap();
    assert_eq!(r.replace(b, R), Err(Failure::Contract));
    assert_eq!(
        r.register(
            c,
            vec![Call(Handle {
                index: 3,
                revision: 1
            })],
            false
        ),
        Err(Failure::Stale)
    );
    let before = r.decompose(h).unwrap().to_vec();
    let next = r.replace(a, A(9)).unwrap();
    for id in [a, b, h] {
        assert_eq!(r.call(id, 0), Err(Failure::Stale));
    }
    assert_eq!(r.plan(task(), &[h]).unwrap_err(), Failure::Stale);
    assert_eq!(r.call(next, 0).unwrap().value, 9);
    let restored = r
        .register(c, before.iter().copied().map(Primitive).collect(), false)
        .unwrap();
    for x in 0..=180 {
        assert_eq!(
            Some(r.call(restored, x).unwrap().value),
            execute(&before, x)
        )
    }
}
#[test]
fn planning_needs_equivalent_semantics() {
    let mut r = Registry::default();
    let c = Contract::default();
    let a = r.register(c, vec![Primitive(A(7))], false).unwrap();
    let b = r
        .register(c, vec![Primitive(R), Primitive(A(7))], false)
        .unwrap();
    let other = r.register(c, vec![Primitive(A(8))], false).unwrap();
    r.observe(other, true).unwrap();
    assert_eq!(r.register(c, vec![Primitive(A(8))], false).unwrap(), other);
    assert_eq!(r.inspect(other).unwrap().observations, 1);
    assert_eq!(r.plan(task(), &[b, a]).unwrap().selected, Some(1));
    assert_eq!(r.plan(task(), &[a, other]).unwrap_err(), Failure::Contract);
    let restricted = r
        .register(Contract { upper: 12, ..c }, vec![Primitive(I)], false)
        .unwrap();
    assert_eq!(r.call(restricted, 13), Err(Failure::Invalid));
    assert!(r.plan(task(), &[restricted]).is_err());
}
#[test]
fn preserve_unit_boundaries_and_required_outputs() {
    let mut r = Registry::default();
    let mut c = Contract {
        tap: Some(1),
        ..Default::default()
    };
    assert_eq!(
        r.register(c, vec![Primitive(U), Primitive(D)], true),
        Err(Failure::Contract)
    );
    c.tap = Some(2);
    let id = r
        .register(c, vec![Primitive(U), Primitive(D), Primitive(M)], true)
        .unwrap();
    let a = r.call(id, 3).unwrap();
    assert_eq!((a.intermediate, a.value), (Some(3), 177));
    let mut t = task();
    t.budget = Some(10);
    assert_eq!(r.plan(t, &[id]).unwrap().selected, None);
}
#[test]
fn registry_limit_and_reuse() {
    let mut r = Registry::default();
    for k in 0..64 {
        r.register(Contract::default(), vec![Primitive(A(k))], true)
            .unwrap();
    }
    assert_eq!(
        r.register(Contract::default(), vec![Primitive(A(64))], true),
        Err(Failure::Capacity)
    );
    assert!(
        r.register(Contract::default(), vec![Primitive(A(63))], true)
            .is_ok()
    );
}
