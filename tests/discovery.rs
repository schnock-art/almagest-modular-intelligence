use ami::registry::{Registry, Request, State};
use ami::shortcut::{Op::*, *};

fn request(path: &[Op]) -> Request<'_> {
    Request {
        i: 0,
        id: 2,
        path,
        revision: 1,
        workspace: true,
        shift: false,
        conditional: true,
        monitor: false,
        toll: 0,
        fault: false,
    }
}

#[test]
fn sampled_fault_rollback_and_dependency_change() {
    let mut r = request(&[F, A(17)]);
    let mut b = Registry::default();
    assert!(b.offer(r, 64, true));
    for i in 1..=2 {
        r.i = i;
        assert_eq!(b.dispatch(r, 10), Some(27));
        assert_eq!(b.active(2), i == 2);
    }
    r.revision = 2;
    assert_eq!(b.dispatch(r, 181), None);
    assert!(!b.active(2));
    r.path = &[R, A(5)];
    assert_eq!(b.dispatch(r, 7), Some(12));
    assert!(!b.contains(2));
    assert!(b.offer(r, 64, true));
    b.dispatch(r, 7);
    b.dispatch(r, 7);
    assert!(b.active(2));
    r.fault = true;
    assert_eq!(b.dispatch(r, 7), Some(12));
    assert_eq!(b.ledger.fallbacks, 1);
    assert_eq!(b.log.back().unwrap().state, State::Retired);
    assert_eq!(b.ledger.stale, 0);
}
#[test]
fn finite_comparison_cannot_authorize_a_rewrite() {
    let p = [F, A(7), M, M];
    let mut winner = propose(&p, true).best().clone();
    assert!(proof(&p, &winner));
    winner.evidence = Evidence::Empirical;
    assert!(!proof(&p, &winner));
    winner.evidence = Evidence::Exact;
    winner.path.push(I);
    assert!(!proof(&p, &winner));
    assert_eq!(decision(89, 90, 1), 0);
    assert_eq!(decision(91, 90, 1), 2);
    assert_eq!(decision(0, 180, 180), 0);
    assert!(!valid(&[I; 17]));
    assert!(!valid(&[U, M, D]));
}
#[test]
fn trace_is_bounded_and_revision_scoped() {
    let mut t = Trace::default();
    for i in 0..300 {
        t.record(Event {
            path: vec![U, D, R],
            input: 3,
            output: Some(3),
            revision: i % 2,
            ns: 1,
            fallback: false,
            correct: None,
        });
    }
    let rows = t.rank();
    assert_eq!(rows.len(), 2);
    assert!(
        rows.iter()
            .all(|r| r.calls == 128 && r.repeats == 127 && r.observed == 0 && !r.shared)
    );
}
#[test]
fn finite_thresholds_match_reference() {
    for x in 0..=180 {
        for h in 0..=180 {
            for u in [0, 2, 40, 180] {
                let expected = if (x as u16 + u as u16) < h as u16 {
                    1
                } else if x as u16 >= h as u16 + u as u16 {
                    2
                } else {
                    0
                };
                assert_eq!(decision(x, h, u), expected)
            }
        }
    }
}
