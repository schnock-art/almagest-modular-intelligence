use ami::a1::*;
use std::process::Command;
fn request(steps: Vec<Op>) -> Request {
    Request {
        schema: "ami.a1.v1".into(),
        observation: "independent".into(),
        domain: "integer.v1".into(),
        steps,
    }
}
fn run(steps: Vec<Op>) -> Result<Value, Error> {
    let r = request(steps);
    let out = plan(&r)?.execute()?;
    assert_eq!(out.observation, r.observation);
    Ok(out.answer())
}
#[test]
fn all_graphs() {
    for directed in [false, true] {
        for n in 1usize..=4 {
            let pairs: Vec<_> = (0..n)
                .flat_map(|i| (0..n).map(move |j| (i, j)))
                .filter(|&(i, j)| if directed { i != j } else { i < j })
                .collect();
            for mask in 0usize..1 << pairs.len() {
                let mut edges = vec![];
                let mut adjacent = [[false; 4]; 4];
                for (bit, &(i, j)) in pairs.iter().enumerate() {
                    if mask & (1 << bit) != 0 {
                        edges.push(Edge {
                            from: Node(i as u8),
                            to: Node(j as u8),
                        });
                        adjacent[i][j] = true;
                        if !directed {
                            adjacent[j][i] = true;
                        }
                    }
                }
                let mut d = [[99; 4]; 4];
                for i in 0..n {
                    for j in 0..n {
                        if adjacent[i][j] {
                            d[i][j] = 1;
                        }
                    }
                }
                for k in 0..n {
                    for i in 0..n {
                        for j in 0..n {
                            d[i][j] = d[i][j].min(d[i][k] + d[k][j]);
                        }
                    }
                }
                let components = (0..n).filter(|&i| (0..i).all(|j| d[i][j] == 99)).count();
                let cyclic = if directed {
                    (0..n).any(|i| d[i][i] < 99)
                } else {
                    edges.len() + components > n
                };
                let mut steps = vec![
                    Op::Graph {
                        graph: Graph {
                            nodes: n as u8,
                            directed,
                            edges,
                        },
                    },
                    Op::Cycle { graph: 0 },
                ];
                for i in 0..n {
                    for j in 0..n {
                        steps.push(Op::Path {
                            graph: 0,
                            from: Node(i as u8),
                            to: Node(j as u8),
                        });
                    }
                }
                let r = request(steps);
                let out = plan(&r).unwrap().execute().unwrap();
                assert_eq!(out.values()[1], Value::Truth(cyclic.into()));
                for (i, row) in d.iter().enumerate().take(n) {
                    for (j, &distance) in row.iter().enumerate().take(n) {
                        let Value::Path(p) = out.values()[2 + i * n + j] else {
                            panic!()
                        };
                        let expected = if i == j {
                            1
                        } else if distance == 99 {
                            0
                        } else {
                            distance + 1
                        };
                        assert_eq!(p.len as usize, expected);
                        if expected > 0 {
                            let nodes = &p.nodes[..expected];
                            assert_eq!(nodes[0], Some(Node(i as u8)));
                            assert_eq!(nodes[expected - 1], Some(Node(j as u8)));
                            for pair in nodes.windows(2) {
                                assert!(
                                    adjacent[pair[0].unwrap().0 as usize]
                                        [pair[1].unwrap().0 as usize]
                                );
                            }
                        }
                    }
                }
            }
        }
    }
}
#[test]
fn logic() {
    let values = [Truth::False, Truth::Unknown, Truth::True];
    for (i, &a) in values.iter().enumerate() {
        for (j, &b) in values.iter().enumerate() {
            for (op, expected) in [
                (Op::And { a: 0, b: 1 }, i.min(j)),
                (Op::Or { a: 0, b: 1 }, i.max(j)),
            ] {
                assert_eq!(
                    run(vec![Op::Truth { value: a }, Op::Truth { value: b }, op]),
                    Ok(Value::Truth(values[expected]))
                );
            }
        }
    }
}
fn interval(lo: i64, hi: i64) -> Op {
    Op::Interval {
        unit: Unit::Count,
        bounds: Some(Bounds { lo, hi }),
    }
}
#[test]
fn intervals_and_rectangles() {
    let space = Space {
        frame: 0,
        unit: Unit::Mm,
    };
    for a in -2..=2 {
        for b in a..=2 {
            for c in -2..=2 {
                for d in c..=2 {
                    let pairs: Vec<_> =
                        (a..=b).flat_map(|x| (c..=d).map(move |y| (x, y))).collect();
                    let expected = if pairs.iter().all(|(x, y)| x > y) {
                        Truth::True
                    } else if pairs.iter().all(|(x, y)| x <= y) {
                        Truth::False
                    } else {
                        Truth::Unknown
                    };
                    assert_eq!(
                        run(vec![
                            interval(a, b),
                            interval(c, d),
                            Op::Above { a: 0, b: 1 }
                        ]),
                        Ok(Value::Truth(expected))
                    );
                    let sums: Vec<_> = pairs.iter().map(|(x, y)| x + y).collect();
                    assert_eq!(
                        run(vec![interval(a, b), interval(c, d), Op::Add { a: 0, b: 1 }]),
                        Ok(Value::Interval(Some(Bounds {
                            lo: *sums.iter().min().unwrap(),
                            hi: *sums.iter().max().unwrap()
                        })))
                    );
                    let region = |l, h| Op::Region {
                        space,
                        lo: [l, l],
                        hi: [h, h],
                    };
                    assert_eq!(
                        run(vec![
                            region(a, b),
                            region(c, d),
                            Op::Intersects { a: 0, b: 1 }
                        ]),
                        Ok(Value::Truth(pairs.iter().any(|(x, y)| x == y).into()))
                    );
                    assert_eq!(
                        run(vec![
                            region(a, b),
                            Op::Point { space, xy: [c, d] },
                            Op::Contains {
                                region: 0,
                                point: 1
                            }
                        ]),
                        Ok(Value::Truth(
                            ((a..=b).contains(&c) && (a..=b).contains(&d)).into()
                        ))
                    );
                }
            }
        }
    }
}
#[test]
fn affine() {
    for a in -3..=3 {
        for b in -3..=3 {
            for x in -4..=4 {
                let expr = || Op::Simplify {
                    terms: vec![[a, b], [b, -a]],
                };
                let y = (a * x + b) + (b * x - a);
                assert_eq!(
                    run(vec![expr(), Op::Evaluate { expr: 0, x }]),
                    Ok(Value::Interval(Some(Bounds { lo: y, hi: y })))
                );
                let same = [0, 1]
                    .iter()
                    .all(|t| a * t + b + b * t - a == x * t + b - a);
                assert_eq!(
                    run(vec![
                        expr(),
                        Op::Simplify {
                            terms: vec![[x, b - a]]
                        },
                        Op::Equivalent { a: 0, b: 1 }
                    ]),
                    Ok(Value::Truth(same.into()))
                );
            }
        }
    }
}
#[test]
fn boundaries() {
    let missing = Op::Interval {
        unit: Unit::Count,
        bounds: None,
    };
    assert_eq!(
        run(vec![missing, interval(1, 2), Op::Above { a: 0, b: 1 }]),
        Ok(Value::Truth(Truth::Unknown))
    );
    let bad = || Op::Simplify {
        terms: vec![[i64::MAX, 0], [1, 0]],
    };
    assert_eq!(run(vec![bad()]).unwrap_err().status, Status::Failed);
    assert_eq!(
        run(vec![bad(), Op::Not { a: 0 }]).unwrap_err().status,
        Status::Incompatible
    );
    assert_eq!(
        run(vec![interval(2, 1)]).unwrap_err().status,
        Status::Invalid
    );
    assert_eq!(
        run(vec![Op::Not { a: 0 }]).unwrap_err().status,
        Status::Invalid
    );
    assert_eq!(
        run(vec![
            interval(1, 2),
            Op::Interval {
                unit: Unit::Mm,
                bounds: None
            },
            Op::Add { a: 0, b: 1 }
        ])
        .unwrap_err()
        .status,
        Status::Incompatible
    );
    assert_eq!(
        run(vec![Op::Simplify {
            terms: vec![[0, 1]; 17]
        }])
        .unwrap_err()
        .status,
        Status::Refused
    );
    assert_eq!(
        run((0..33).map(|_| interval(0, 0)).collect())
            .unwrap_err()
            .status,
        Status::Refused
    );
    let mut r = request(vec![interval(1, 2)]);
    r.domain = "float".into();
    assert_eq!(plan(&r).unwrap_err().reason, "domain");
    r.schema = "v2".into();
    assert_eq!(plan(&r).unwrap_err().reason, "schema");
    let edge = || Edge {
        from: Node(1),
        to: Node(0),
    };
    assert_eq!(
        run(vec![Op::Graph {
            graph: Graph {
                nodes: 2,
                directed: false,
                edges: vec![edge(), edge()]
            }
        }])
        .unwrap_err()
        .status,
        Status::Invalid
    );
}
#[test]
fn cli() {
    let cli = |args: &[&str]| {
        let out = Command::new(env!("CARGO_BIN_EXE_ami"))
            .arg("a1")
            .args(args)
            .output()
            .unwrap();
        let ok = out.status.success();
        let json: serde_json::Value =
            serde_json::from_slice(if ok { &out.stdout } else { &out.stderr }).unwrap();
        (ok, json)
    };
    assert_eq!(cli(&["list"]).1.as_array().unwrap().len(), 22);
    assert_eq!(cli(&["inspect"]).1["schema"], "ami.a1.v1");
    for (name, want) in [
        ("instrument", "unknown"),
        ("route", "true"),
        ("warehouse", "false"),
    ] {
        let path = format!("fixtures/a1/{name}.json");
        let (ok, out) = cli(&["run", &path]);
        assert!(ok);
        assert_eq!(out["answer"]["truth"], want);
        assert_eq!(out["request"]["observation"], format!("{name}-01"));
        let plan = cli(&["plan", &path]).1;
        assert_eq!(plan["ports"], out["ports"]);
        assert_eq!(plan["request"], out["request"]);
    }
    for (name, want) in [("refusal", "refused"), ("incompatible", "incompatible")] {
        let (ok, out) = cli(&["run", &format!("fixtures/a1/{name}.json")]);
        assert!(!ok);
        assert_eq!(out["code"], want);
    }
}

#[test]
fn arithmetic_and_capacity() {
    let s = Space {
        frame: 3,
        unit: Unit::Pixel,
    };
    let point = |x| Op::Point {
        space: s,
        xy: [x, 0],
    };
    let high = || interval(i64::MAX, i64::MAX);
    for steps in [
        vec![high(), high(), Op::Add { a: 0, b: 1 }],
        vec![
            point(i64::MIN),
            point(i64::MAX),
            Op::Distance { a: 0, b: 1 },
        ],
        vec![
            point(i64::MAX),
            Op::Vector {
                space: s,
                xy: [1, 0],
            },
            Op::Translate {
                point: 0,
                vector: 1,
                to_frame: 9,
            },
        ],
        vec![
            Op::Simplify {
                terms: vec![[i64::MAX, 0]],
            },
            Op::Evaluate { expr: 0, x: 2 },
        ],
    ] {
        assert_eq!(run(steps).unwrap_err().status, Status::Failed);
    }
    let g = Graph {
        nodes: 16,
        directed: true,
        edges: (0..15)
            .map(|i| Edge {
                from: Node(i),
                to: Node(i + 1),
            })
            .collect(),
    };
    let Ok(Value::Path(p)) = run(vec![
        Op::Graph { graph: g },
        Op::Path {
            graph: 0,
            from: Node(0),
            to: Node(15),
        },
    ]) else {
        panic!()
    };
    assert_eq!(p.len, 16);
    assert!(run((0..32).map(|_| interval(0, 1)).collect()).is_ok());
    assert!(
        serde_json::from_str::<Op>(
            r#"{"op":"interval","unit":"count","bounds":{"lo":1,"hi":2},"probability":0.99}"#
        )
        .is_err()
    );
    assert!(serde_json::from_str::<Op>(r#"{"op":"truth","value":true}"#).is_err());
}
