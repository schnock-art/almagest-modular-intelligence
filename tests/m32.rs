use ami::{Representation, m32::*};

#[test]
fn ranking_dependencies_and_contract_boundaries() {
    let task = Task {
        domain: Domain::A,
        threshold: 10,
        request: Request::Both,
        mandatory: false,
        fallback: false,
        budget: None,
        max_error: None,
    };
    let route = Capability {
        representation: Representation::AngularDistanceDegreesV1,
        degrees: true,
        ecliptic: true,
        depth: 1,
        primary: Branch {
            domain: None,
            output: Output::Identity,
            floor: Evidence::Unknown,
            error: None,
            ticks: None,
            revision: 1,
            source: 42,
        },
        fallback: None,
    };
    let mut registry = [route; 3];
    registry[1].primary.ticks = Some(5);
    let saved = plan(task, &registry[..2], Policy::Aware);
    assert_eq!(saved.selected, Some(1));
    registry[2].primary.revision += 1;
    assert!(saved.current(task, &registry[..2]));
    registry[1].primary.revision += 1;
    assert!(!saved.current(task, &registry[..2]));
    registry[1].primary.revision -= 1;
    registry[0].primary.ticks = Some(1);
    assert!(!saved.current(task, &registry[..2]));
    assert_eq!(plan(task, &registry[..2], Policy::Aware).selected, Some(0));
    let certified = Task {
        max_error: Some(0),
        ..task
    };
    assert_eq!(route.feasible(certified), Err(Reason::Certificate));
    assert!(!saved.current(certified, &registry[..2]));
    let mut changed = route;
    changed.ecliptic = false;
    assert_eq!(changed.feasible(task), Err(Reason::Type));
    changed = route;
    changed.representation = Representation::LongitudeDegreesV1;
    assert_eq!(changed.feasible(task), Err(Reason::Type));
    changed = route;
    changed.primary.output = Output::Constant(181);
    assert_eq!(changed.feasible(task), Err(Reason::Invalid));
}
