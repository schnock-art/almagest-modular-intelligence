use ami::a1::{Bounds, Truth};
use ami::a2::{self, Input, Route, TASKS, Task, Template};
use std::process::Command;

fn input() -> Input {
    serde_json::from_str(include_str!("../fixtures/a2/panel.json")).unwrap()
}
fn agree(r: &Input, q: Task) -> a2::Result<a2::Decision> {
    let plan = Template::new(r, q);
    let expected = a2::run(r, q, Route::Fixed, None);
    for m in [Route::Fresh, Route::Reuse, Route::Text] {
        let other = if m == Route::Reuse && plan.is_err() {
            plan.as_ref()
                .map_err(|e| *e)
                .and_then(|t| t.bind(r)?.execute())
        } else {
            a2::run(r, q, m, plan.as_ref().ok())
        };
        assert_eq!(expected, other);
    }
    if let Ok(t) = plan
        && let Ok(b) = t.bind(r)
    {
        b.verify_immutable().unwrap();
    }
    expected
}
#[test]
fn stream_and_revision() {
    let mut r = input();
    let q = Task::Joint;
    let t = Template::new(&r, q).unwrap();
    let first = t.bind(&r).unwrap().execute().unwrap();
    assert_eq!(first.answer, Truth::True);
    let update = |r: &mut Input, rev: u64, seq: u64| {
        let id = format!("a2/{rev}/{seq}/{seq:032x}");
        let parent = format!("{id}/crop/16/0/800/400");
        r.observation.id = id.clone();
        r.expected.id = id.clone();
        r.region.parent = id;
        r.observation.sequence = seq;
        r.expected.sequence = seq;
        r.observation.timestamp_ns = Some(seq);
        r.expected.timestamp_ns = Some(seq);
        r.observation.revision = rev;
        r.region.revision = rev;
        r.expected.context.revision = rev;
        r.region.id = parent.clone();
        for tok in &mut r.tokens {
            tok.source = parent.clone();
        }
    };
    update(&mut r, 1, 101);
    r.tokens[1].text = "B 24.0 C".into();
    let second = t.bind(&r).unwrap().execute().unwrap();
    assert_ne!(second.source, first.source);
    assert_eq!(second.answer, Truth::False);
    assert_eq!(second, agree(&r, q).unwrap());
    r.tokens[0].source = first.region;
    assert_eq!(t.bind(&r).err().unwrap().reason, "token_source");
    update(&mut r, 2, 102);
    assert_eq!(t.bind(&r).err().unwrap().reason, "template_context");
    assert_eq!(agree(&r, q).unwrap().answer, Truth::False);
    assert_eq!(
        a2::run(&r, Task::Selected, Route::Reuse, Some(&t))
            .unwrap_err()
            .reason,
        "template_task"
    );
}
#[test]
fn rounding_and_constraints() {
    for (text, lo, hi) in [
        ("0", -500, 500),
        ("-0.000001", -1, 0),
        ("25.000001", 25000, 25001),
        ("-1.002500", -1003, -1002),
        ("1.2", 1150, 1250),
        ("-1.23", -1235, -1225),
    ] {
        let mut r = input();
        r.tokens[1].text = format!("B {text} C");
        assert_eq!(
            agree(&r, Task::Warmer).unwrap().facts.b.bounds,
            Bounds { lo, hi }
        );
    }
    for (b, expected) in [
        ("26.3", Truth::True),
        ("26.2", Truth::Unknown),
        ("26.0", Truth::False),
    ] {
        let mut r = input();
        r.tokens[1].text = format!("B {b} C");
        assert_eq!(agree(&r, Task::Warmer).unwrap().answer, expected);
    }
}
#[test]
fn refusal_and_geometry() {
    let mut r = input();
    r.tokens.remove(0);
    assert_eq!(agree(&r, Task::Selected).unwrap().answer, Truth::True);
    assert_eq!(agree(&r, Task::Joint).unwrap_err().kind, "insufficient");
    r.tokens[0].confidence = 49.;
    assert_eq!(agree(&r, Task::Selected).unwrap_err().kind, "refused");
    let r = input();
    let t = Template::new(&r, Task::Selected).unwrap();
    for j in 0..12 {
        let mut x = r.clone();
        match j {
            0 => x.expected.id = "stale".into(),
            1 => x.observation.clock = None,
            2 => x.region.to_parent[0][0] = 2,
            3 => x.region.parent = "other".into(),
            4 => x.tokens[1].text = "B 35 V".into(),
            5 => x.tokens[1].text = "A 10 C".into(),
            6 => x.representation.revision.clear(),
            7 => x.tokens[1].region[0] = 1,
            8 => x.expected.context.size = [1, 1],
            9 => x.endpoint = "stale".into(),
            10 => x.observation.valid = false,
            _ => {
                x.observation.calibration = Some(ami::perception::Calibration {
                    identity: "test".into(),
                    revision: 2,
                    intrinsics: None,
                    extrinsics: None,
                })
            }
        }
        assert!(t.bind(&x).is_err());
        for q in TASKS {
            assert!(agree(&x, q).is_err());
        }
    }
}
#[test]
fn cli_trace() {
    for action in ["plan", "bind", "trace"] {
        let o = Command::new(env!("CARGO_BIN_EXE_ami"))
            .args(["a2", action, "joint", "fixtures/a2/panel.json"])
            .output()
            .unwrap();
        assert!(o.status.success());
        let v: serde_json::Value = serde_json::from_slice(&o.stdout).unwrap();
        if action == "trace" {
            assert_eq!(v["trace"].as_array().unwrap().len(), 22);
            assert_eq!(v["decision"]["source"], v["input"]["observation"]["id"]);
            assert_eq!(v["decision"]["answer"], "true");
        }
    }
    let bad = Command::new(env!("CARGO_BIN_EXE_ami"))
        .args(["a2", "bind", "selected", "fixtures/a1/instrument.json"])
        .output()
        .unwrap();
    assert!(!bad.status.success());
}
