use ami::{Adapter, Registry, SemanticDescriptor};

fn fixture() -> ami::Request {
    ami::parse_request(include_str!("../fixtures/converted.json")).unwrap()
}
fn close(a: f64, b: f64) {
    assert!((a - b).abs() <= 1e-10, "{a} != {b}");
}

#[test]
fn fixtures_and_plan_execution_agree() {
    let registry = Registry::default();
    for (data, adapters) in [
        (include_str!("../fixtures/converted.json"), [false, true]),
        (include_str!("../fixtures/direct.json"), [false, false]),
    ] {
        let r = ami::parse_request(data).unwrap();
        let p = ami::plan(&r, &registry).unwrap();
        let json = serde_json::to_value(&p).unwrap();
        for (i, expected) in adapters.into_iter().enumerate() {
            assert_eq!(!json["inputs"][i]["adapter"].is_null(), expected);
        }
        close(ami::execute(&r, &p, &registry).unwrap().value, 2.0);
        assert_eq!(
            serde_json::to_value(&p).unwrap(),
            serde_json::to_value(ami::run(&r, &registry).unwrap().plan).unwrap()
        );
    }
    for (data, code) in [
        (
            include_str!("../fixtures/frame-mismatch.json"),
            "frame_mismatch",
        ),
        (
            include_str!("../fixtures/time-mismatch.json"),
            "time_mismatch",
        ),
    ] {
        assert_eq!(
            ami::plan(&ami::parse_request(data).unwrap(), &registry)
                .unwrap_err()
                .code,
            code
        );
    }
}
#[test]
fn conversions_domains_and_stale_plans() {
    let registry = Registry::default();
    let mut r = fixture();
    r.inputs.a.unit = "turn".into();
    r.inputs.a.value = 0.25;
    r.inputs.b.value = 0.75;
    close(ami::run(&r, &registry).unwrap().result.value, 180.0);
    r.inputs.a.unit = "deg".into();
    r.inputs.a.value = 0.0;
    r.inputs.b.value = 0.0;
    let p = ami::plan(&r, &registry).unwrap();
    close(ami::execute(&r, &p, &registry).unwrap().value, 0.0);
    r.inputs.b.time = "different".into();
    assert_eq!(
        ami::execute(&r, &p, &registry).unwrap_err().code,
        "time_mismatch"
    );
    r.inputs.b.time = r.inputs.a.time.clone();
    r.inputs.b.value = 1.0_f64.next_down();
    assert!(ami::execute(&r, &p, &registry).is_ok());
    r.inputs.a.value = f64::NAN;
    assert_eq!(
        ami::execute(&r, &p, &registry).unwrap_err().code,
        "invalid_value"
    );
    for value in [-1.0, 360.0, f64::INFINITY] {
        r.inputs.a.value = value;
        assert_eq!(ami::plan(&r, &registry).unwrap_err().code, "invalid_value");
    }
    r.inputs.a.value = 0.0;
    r.inputs.a.unit = "turn".into();
    assert_eq!(
        ami::execute(&r, &p, &registry).unwrap_err().code,
        "stale_plan"
    );
    r.inputs.b.kind = "angular_distance.v1".into();
    assert_eq!(ami::plan(&r, &registry).unwrap_err().code, "kind_mismatch");
    let mut changed = registry.clone();
    changed.adapters.clear();
    assert_eq!(
        ami::execute(
            &fixture(),
            &ami::plan(&fixture(), &registry).unwrap(),
            &changed
        )
        .unwrap_err()
        .code,
        "stale_plan"
    );
}
#[test]
fn missing_ambiguous_and_invalid_json() {
    let r = fixture();
    let mut registry = Registry::default();
    registry.adapters.clear();
    assert_eq!(ami::plan(&r, &registry).unwrap_err().code, "no_adapter");
    registry = Registry::default();
    registry.adapters.push(Adapter {
        id: "other.v1".into(),
        from_unit: "turn".into(),
        to_unit: "deg".into(),
    });
    assert_eq!(
        ami::plan(&r, &registry).unwrap_err().code,
        "ambiguous_adapter"
    );
    let s = include_str!("../fixtures/converted.json");
    assert!(ami::parse_request(&s.replace("\"unit\":\"deg\",", "")).is_err());
    assert!(ami::parse_request(&s.replace("\"schema\":", "\"extra\":1,\"schema\":")).is_err());
    let mut bad = fixture();
    bad.schema = "ami.request.v2".into();
    assert_eq!(
        ami::plan(&bad, &Registry::default()).unwrap_err().code,
        "schema_mismatch"
    );
    assert!(!ami::semantic_compatible(
        &SemanticDescriptor {
            space_id: "one".into(),
            dimensions: 4
        },
        &SemanticDescriptor {
            space_id: "two".into(),
            dimensions: 4
        }
    ));
}
#[test]
fn deterministic_sweep_and_symmetry() {
    let registry = Registry::default();
    let mut r = fixture();
    for i in 0..10000 {
        r.inputs.a.value = ((i * 37 % 36000) as f64) / 100.0;
        r.inputs.b.value = ((i * 73 % 10000) as f64) / 10000.0;
        let delta = (r.inputs.a.value - r.inputs.b.value * 360.0).to_radians();
        let oracle = delta.sin().abs().atan2(delta.cos()).to_degrees();
        let forward = ami::run(&r, &registry).unwrap().result.value;
        close(forward, oracle);
        std::mem::swap(&mut r.inputs.a, &mut r.inputs.b);
        close(ami::run(&r, &registry).unwrap().result.value, forward);
        std::mem::swap(&mut r.inputs.a, &mut r.inputs.b);
    }
}

#[test]
fn registry_binding_tracks_effective_routes() {
    let r = fixture();
    let registry = Registry::default();
    let p = ami::plan(&r, &registry).unwrap();
    assert!(ami::execute(&r, &p, &registry.clone()).is_ok());
    let mut changed = registry.clone();
    changed.adapters.push(Adapter {
        id: "unrelated.v1".into(),
        from_unit: "other".into(),
        to_unit: "deg".into(),
    });
    assert!(ami::execute(&r, &p, &changed).is_ok());
    changed.adapters.push(registry.adapters[0].clone());
    assert_eq!(
        ami::execute(&r, &p, &changed).unwrap_err().code,
        "stale_plan"
    );
    changed = registry.clone();
    changed.adapters[0].id = "changed.v1".into();
    assert_eq!(
        ami::execute(&r, &p, &changed).unwrap_err().code,
        "stale_plan"
    );
    changed = registry.clone();
    changed.adapters[0].to_unit = "other".into();
    assert_eq!(
        ami::execute(&r, &p, &changed).unwrap_err().code,
        "stale_plan"
    );
}

#[test]
fn nearest_turn_below_one_produces_nearest_degree_below_360() {
    let turn = 1.0_f64.next_down();
    assert_eq!((turn * 360.0).to_bits(), 360.0_f64.next_down().to_bits());
    let mut r = fixture();
    r.inputs.a.value = 0.0;
    r.inputs.b.value = turn;
    let result = ami::run(&r, &Registry::default()).unwrap().result.value;
    assert_eq!(result.to_bits(), (360.0 - 360.0_f64.next_down()).to_bits());
}
