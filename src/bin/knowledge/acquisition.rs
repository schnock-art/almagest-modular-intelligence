use super::*;
fn derive(j: usize, n: usize) -> Line {
    let mut v = j;
    for i in 0..n {
        v = (3 * v + i + j) % 100;
    }
    Line(1, v as u8)
}
fn learn(public: bool, j: usize, m: Line, n: usize, b: &mut Bill) -> (Points, Line) {
    let source = if public {
        b.work += 32 * n;
        derive(j, n * 32)
    } else {
        m
    };
    let p = source.observe(n as u8, b);
    let model = fit(&p, b).unwrap();
    (p, model)
}
pub fn economics(s: u64) -> Value {
    arms(
        &[
            "retain",
            "rediscover",
            "compact",
            "examples",
            "dense",
            "recipe",
            "delegate",
            "predict",
        ],
        |arm, b| {
            let mut cells = vec![];
            for public in [false, true] {
                for bands in [2, 12] {
                    for n in [2, 8] {
                        for uses in [2, 64] {
                            for price in [1, 12] {
                                for refresh in [false, true] {
                                    let local = 2 * n + 1 + if public { 32 * n } else { 0 };
                                    let policy = if arm == "predict" {
                                        if 2 * price + 2 < local {
                                            "compact"
                                        } else {
                                            "retain"
                                        }
                                    } else {
                                        arm
                                    };
                                    let before = b.loss();
                                    let mut source = vec![];
                                    let mut teacher = vec![];
                                    let mut student = vec![];
                                    let mut table = vec![];
                                    let mut ready = 0;
                                    for epoch in 0..2 {
                                        let offset = if refresh && epoch == 1 { 100 } else { 0 };
                                        if epoch == 0 || refresh {
                                            source.clear();
                                            teacher.clear();
                                            student.clear();
                                            table.clear();
                                            for j in 0..bands {
                                                let key = j + offset;
                                                let m = if public {
                                                    derive(key, 32 * n)
                                                } else {
                                                    truth(s, key)
                                                };
                                                source.push(m);
                                                let (p, t) = learn(public, key, m, n, b);
                                                teacher.push(t);
                                                let received = match policy {
                                                    "retain" => Some(learn(public, key, m, n, b).1),
                                                    "compact" => {
                                                        b.send(2, price);
                                                        receive(t.packet(), b)
                                                    }
                                                    "examples" | "recipe" => {
                                                        let count =
                                                            if policy == "recipe" { 2 } else { n };
                                                        b.send(2 * count, price);
                                                        fit(&p[..count], b)
                                                    }
                                                    "dense" => {
                                                        let values: Vec<_> =
                                                            (0..16).map(|x| t.at(x)).collect();
                                                        b.work += 16;
                                                        b.send(16, price);
                                                        b.validation += 1;
                                                        assert_eq!(values[0], p[0].1);
                                                        table.push(values);
                                                        None
                                                    }
                                                    _ => None,
                                                };
                                                if let Some(line) = received {
                                                    if policy != "retain" {
                                                        b.validation += 1;
                                                        assert_eq!(line.at(0), p[0].1);
                                                    }
                                                    student.push(line);
                                                }
                                            }
                                        }
                                        b.storage += (bands * 2usize).div_ceil(16);
                                        b.storage += match policy {
                                            "dense" => bands,
                                            "delegate" | "rediscover" => 0,
                                            _ => (bands * 2usize).div_ceil(16),
                                        };
                                        for i in 0..uses {
                                            let j = i % bands;
                                            let x = input(s, i + epoch * uses);
                                            let y = match policy {
                                                "dense" => table[j][x as usize],
                                                "delegate" => {
                                                    b.send(3, price);
                                                    teacher[j].at(x)
                                                }
                                                "rediscover" => {
                                                    learn(public, j + offset, source[j], n, b)
                                                        .1
                                                        .at(x)
                                                }
                                                _ => student[j].at(x),
                                            };
                                            b.work += 1;
                                            if epoch == 0 && i == 0 {
                                                ready = b.loss() - before;
                                            }
                                            b.score(Some(y), source[j].at(x));
                                        }
                                    }
                                    cells.push(json!([
                                        public,
                                        bands,
                                        n,
                                        uses,
                                        price,
                                        refresh,
                                        b.loss() - before,
                                        ready,
                                        policy
                                    ]));
                                }
                            }
                        }
                    }
                }
            }
            json!(cells)
        },
    )
}
pub fn private(s: u64) -> Value {
    arms(
        &[
            "isolated",
            "capability",
            "examples",
            "delegate",
            "central_fit",
            "central_route",
            "oracle",
        ],
        |arm, b| {
            let mut cells = vec![];
            for env in ["same", "disjoint", "partial", "conflict", "private"] {
                let before = b.loss();
                let good = b.correct;
                let a = truth(s, 0);
                let c = truth(s, 1);
                let m = fit(&a.observe(4, b), b).unwrap();
                let raw = c.observe(4, b);
                let local = match env {
                    "same" => c.observe(4, b),
                    "partial" => c.observe(1, b),
                    "conflict" => {
                        let mut p = c.observe(4, b);
                        p.push((0, p[0].1 + 1));
                        b.obs += 1;
                        p
                    }
                    _ => vec![],
                };
                let mut other = fit(&local, b);
                let mut delegated = false;
                if other.is_none() {
                    match arm {
                        "capability" | "central_route" => {
                            let t = fit(&raw, b).unwrap();
                            b.send(2, 1);
                            other = receive(t.packet(), b);
                        }
                        "central_fit" | "examples" if env != "private" => {
                            b.send(8, 1);
                            other = fit(&raw, b);
                        }
                        "delegate" => {
                            other = fit(&raw, b);
                            delegated = true;
                        }
                        "oracle" => other = Some(c),
                        _ => (),
                    }
                }
                for i in 0..128 {
                    let x = input(s, i);
                    let y = other.map(|q| {
                        b.work += 2;
                        if delegated {
                            b.send(2, 1);
                        }
                        q.at(m.at(x))
                    });
                    b.score(y, c.at(a.at(x)));
                }
                cells.push(json!([env, b.loss() - before, b.correct - good]));
            }
            json!(cells)
        },
    )
}
pub fn teach(s: u64) -> Value {
    arms(
        &[
            "independent",
            "selected",
            "examples",
            "tagged",
            "dense",
            "unadapted",
            "delegate",
        ],
        |arm, b| {
            let mut cells = vec![];
            for known in [0, 6, 12] {
                for reverse in [false, true] {
                    let before = b.loss();
                    let good = b.correct;
                    let mut online = 0;
                    if arm != "independent" {
                        b.send(12, 1);
                    }
                    for j in 0..12 {
                        let m = truth(s, j);
                        let p = m.observe(8, b);
                        let t = fit(&p, b).unwrap();
                        let mut table = vec![];
                        let student = if j < known {
                            Some(t)
                        } else {
                            match arm {
                                "independent" => fit(&m.observe(8, b), b),
                                "selected" | "examples" => {
                                    let n = if arm == "selected" {
                                        b.planning += 2;
                                        2
                                    } else {
                                        8
                                    };
                                    b.send(n * 2, 1);
                                    fit(&p[..n], b)
                                }
                                "tagged" | "unadapted" => {
                                    b.send(2, 1);
                                    if reverse && arm == "unadapted" {
                                        None
                                    } else {
                                        let mut packet = t.packet();
                                        if reverse {
                                            packet.reverse();
                                            b.work += 1;
                                        }
                                        let [a, c] = packet;
                                        receive(if reverse { [c, a] } else { [a, c] }, b)
                                    }
                                }
                                "dense" => {
                                    b.send(16, 1);
                                    b.work += 16;
                                    table = (0..16).map(|x| t.at(x)).collect();
                                    None
                                }
                                _ => None,
                            }
                        };
                        for x in 8..16 {
                            let y = student
                                .map(|q| q.at(x))
                                .or_else(|| table.get(x as usize).copied());
                            if arm == "delegate" && y.is_none() {
                                b.send(3, 1);
                                b.work += 1;
                                online += usize::from(t.at(x) == m.at(x));
                            }
                            b.work += usize::from(y.is_some());
                            b.score(y, m.at(x));
                        }
                    }
                    cells.push(json!([
                        known,
                        reverse,
                        b.loss() - before,
                        b.correct - good,
                        online
                    ]));
                }
            }
            json!(cells)
        },
    )
}
pub fn compose(s: u64) -> Value {
    arms(
        &[
            "isolated",
            "compose",
            "delegate",
            "central",
            "reversed",
            "duplicate",
            "exhaustive",
            "third",
        ],
        |arm, b| {
            let original = [truth(s, 0), truth(s, 1)];
            let [a, c] = original.map(|v| fit(&v.observe(4, b), b).unwrap());
            let mut graph = vec![a];
            match arm {
                "isolated" => (),
                "duplicate" => graph.push(a),
                "delegate" => graph.push(c),
                _ => {
                    b.send(2, 1);
                    graph.push(receive(c.packet(), b).unwrap());
                }
            }
            if arm == "reversed" {
                graph.reverse();
            }
            if arm == "third" {
                b.send(4, 1);
                graph = graph
                    .iter()
                    .map(|v| receive(v.packet(), b).unwrap())
                    .collect();
            }
            if arm == "exhaustive" {
                b.planning += 2;
                let mut other = graph.clone();
                other.reverse();
                std::hint::black_box(chain(&other, 8));
                b.work += 2;
            }
            let mut distinct = 0;
            for i in 0..128 {
                let x = input(s, i);
                let expected = chain(&original, x);
                distinct += usize::from(expected != a.at(x) && expected != c.at(x));
                let y = (graph.len() == 2).then(|| {
                    b.work += 2;
                    if arm == "delegate" {
                        b.send(2, 1);
                    }
                    chain(&graph, x)
                });
                b.score(y, expected);
            }
            assert_eq!([a, c], original);
            json!({"distinct":distinct})
        },
    )
}
pub fn generations(s: u64) -> Value {
    arms(
        &[
            "reset",
            "inherit",
            "continuous",
            "archive",
            "raw",
            "redundant",
            "half",
            "damaged",
            "verified",
        ],
        |arm, b| {
            let mut models = Vec::<Line>::new();
            let mut raw = vec![];
            let mut reference = vec![];
            let mut phases = vec![];
            for generation in 0..6 {
                let (start, bytes, correct, obs, cpu) =
                    (b.loss(), b.bytes, b.correct, b.obs, b.cpu());
                match arm {
                    "reset" => models.clear(),
                    "continuous" => (),
                    "raw" => {
                        b.send(raw.len() * 8, 1);
                        models = raw.iter().map(|p: &Points| fit(p, b).unwrap()).collect();
                    }
                    _ => {
                        let mut packets: Vec<_> = models.iter().map(|m| m.packet()).collect();
                        if arm == "half" {
                            packets.truncate(packets.len() / 2);
                        }
                        let second = matches!(arm, "verified" | "redundant");
                        let backup = if second { packets.clone() } else { vec![] };
                        b.send(packets.len() * 2 + backup.len() * 2, 1);
                        if arm == "archive" {
                            b.storage += packets.len() * 2;
                        }
                        if generation == 3 && matches!(arm, "damaged" | "verified") {
                            packets[0][0] = packets[0][0] % 4 + 1;
                        }
                        if arm == "verified" {
                            b.validation += packets.len();
                            if packets != backup {
                                packets = backup;
                            }
                        }
                        models = packets
                            .into_iter()
                            .map(|p| receive(p, b).unwrap())
                            .collect();
                    }
                }
                for j in generation * 2..generation * 2 + 2 {
                    let m = truth(s, j);
                    reference.push(m);
                    let p = m.observe(4, b);
                    models.push(fit(&p, b).unwrap());
                    if arm == "raw" {
                        raw.push(p);
                    }
                }
                b.storage += models.len();
                for t in 0..32 {
                    let x = input(s, 32 * generation + t);
                    let y = (models.len() == reference.len()).then(|| {
                        b.work += models.len();
                        chain(&models, x)
                    });
                    b.score(y, chain(&reference, x));
                }
                assert!(
                    models.len() <= 12
                        && b.bytes - bytes <= 192
                        && b.obs - obs <= 8
                        && b.cpu() - cpu <= 4096
                );
                phases.push([models.len(), b.correct - correct, b.loss() - start]);
            }
            json!(phases)
        },
    )
}
