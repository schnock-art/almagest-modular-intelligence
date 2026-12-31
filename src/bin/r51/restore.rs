use super::*;
use std::fs;
const EVENTS: [&str; 14] = [
    "same",
    "source",
    "assumption",
    "unit",
    "domain",
    "dependency",
    "version",
    "revoked",
    "absent",
    "missing",
    "corrupt",
    "conflict",
    "exception",
    "interrupted",
];
fn record(seed: usize, i: usize) -> [usize; 5] {
    [seed, i, 1, 1, distance(seed + i, 480 + i) as usize]
}
fn prepare(s: usize) -> Value {
    let rows: Vec<_> = (0..8).map(|i| record(s, i)).collect();
    let b = serde_json::to_vec(&rows).unwrap();
    let mut f = File::options()
        .create_new(true)
        .write(true)
        .open("pending")
        .unwrap();
    f.write_all(&b).unwrap();
    f.sync_all().unwrap();
    drop(f);
    assert!(!std::path::Path::new("snapshot").exists());
    fs::rename("pending", "snapshot").unwrap();
    fs::write("partial", &b[..b.len() / 2]).unwrap();
    let mut bad = rows.clone();
    bad[s % 8][4] = (bad[s % 8][4] + 1) % 181;
    fs::write("bad", serde_json::to_vec(&bad).unwrap()).unwrap();
    json!({"bytes":b.len()})
}
fn experience(q: &Q) -> Value {
    // The exam process receives no original seed. Its only optional inputs
    // are a scalar procedure and an explicit source pair.
    let start = Instant::now();
    let pair: Option<[usize; 2]> = match q.arm.as_str() {
        "retained" => Some([q.n, q.cold]),
        "archived" => Some(serde_json::from_slice(&fs::read("experience").unwrap()).unwrap()),
        _ => None,
    };
    let program = (q.seed < 181).then_some(q.seed);
    let answers: Vec<_> = (0..64)
        .map(|i| program.map(|k| (180 + k - i * 7 % 181) % 181))
        .collect();
    let revised =
        pair.and_then(|[x, y]| (Some((x + y) % 181) == program).then_some((x + 2 * y) % 181));
    let elapsed = ns(start);
    json!({"wall":elapsed,"answers":answers,"explanation":pair,"revision":revised,"exception":pair.map(|p|p[1])})
}
pub(super) fn run(q: &Q) -> Value {
    if q.kind == "prepare" {
        return prepare(q.seed);
    }
    if q.kind == "learn" {
        let pair = [q.n, q.cold];
        let k = (pair[0] + pair[1]) % 181;
        if q.arm == "archived" {
            let mut f = File::options()
                .create_new(true)
                .write(true)
                .open("experience")
                .unwrap();
            f.write_all(&serde_json::to_vec(&pair).unwrap()).unwrap();
            f.sync_all().unwrap()
        }
        return json!({"program":k});
    }
    if q.kind == "experience" {
        return experience(q);
    }
    let root = q.seed % 8;
    let mut out = Vec::new();
    for event in EVENTS {
        let t0 = Instant::now();
        let file = match event {
            "corrupt" => "bad",
            "interrupted" => "partial",
            _ => "snapshot",
        };
        let bytes = if q.arm == "reacquire" {
            vec![]
        } else {
            fs::read(file).unwrap()
        };
        let read = ns(t0);
        let t = Instant::now();
        let decoded = serde_json::from_slice::<[[usize; 5]; 8]>(&bytes).ok();
        let parse = ns(t);
        let mut work = [0u64; 2];
        let mut touched = 0;
        let mut released = [false; 8];
        let mut answers = [None; 8];
        for (i, v) in answers.iter_mut().enumerate() {
            let changed = i == root;
            let row = decoded.map(|rows| rows[i]);
            if q.arm == "blind" {
                *v = row.map(|r| r[4]);
                released[i] = row.is_some();
                continue;
            }
            let t = Instant::now();
            if changed
                && matches!(
                    event,
                    "revoked" | "unit" | "domain" | "absent" | "missing" | "conflict"
                )
            {
                work[0] += ns(t);
                continue;
            }
            let source = q.seed + i;
            let current = source + usize::from(changed && matches!(event, "source" | "dependency"));
            let incompatible = changed
                && matches!(
                    event,
                    "source" | "dependency" | "assumption" | "version" | "exception"
                );
            let valid = q.arm != "full"
                && row.is_some_and(|[s, id, ver, unit, k]| {
                    (s, id, ver, unit) == (q.seed, i, 1, 1) && k == verify(source, 480 + i) as usize
                });
            work[0] += ns(t);
            let t = Instant::now();
            let rebuild = matches!(q.arm.as_str(), "full" | "reacquire") || incompatible || !valid;
            if rebuild {
                touched += 1;
                let mut k = if q.arm == "repair" && valid && current == source {
                    row.unwrap()[4]
                } else {
                    distance(current, 480 + i) as usize
                };
                if changed && event == "assumption" {
                    k /= 2
                }
                if changed && event == "exception" {
                    k = 180
                }
                *v = Some(k);
                if q.arm == "full" && !incompatible && row == Some([q.seed, i, 1, 1, k]) {
                    released[i] = true;
                }
            } else {
                *v = row.map(|r| r[4]);
                released[i] = true;
            }
            work[1] += ns(t)
        }
        let wall = ns(t0);
        out.push(json!({"event":event,"wall":wall,"read":read,"parse":parse,"work":work,"answers":answers,"released":released,"touched":touched,"bytes":bytes.len()}))
    }
    json!({"events":out})
}
