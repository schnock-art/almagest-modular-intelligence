use ami::memory::*;
pub fn synthetic(i: usize) -> Record {
    Record {
        id: format!("key-{i}"),
        scope: Scope {
            workload: format!("dot-{}", i % 7),
            implementation: "v1".into(),
            hardware: "cpu".into(),
            frame: "queue".into(),
            units: "ns".into(),
        },
        created: 0,
        observed: 0,
        expires: 100,
        source: "trial-0".into(),
        dependencies: Default::default(),
        data: Experience::Decision {
            accept: i.is_multiple_of(2),
        },
        cost_ns: 0,
    }
}
