use super::*;
fn probes(lib: &Library, seed: u64, returning: bool) -> Value {
    let mut costs = [0; 2];
    let mut routes = Vec::new();
    for i in 0..128 {
        let k = 1 + draw(seed, i + 800, 1) % if returning { 4 } else { 8 };
        let fast = lib.contains(&k);
        routes.push(fast);
        costs[(k - 1) / 4] += if fast { 5 } else { 61 };
        let x = draw(seed, i + 800, 2) % 181;
        assert_eq!(apply(k, x, fast), (x + k) % 181);
    }
    let mut canonical = lib.clone();
    canonical.sort();
    json!({"keys":canonical,"cost":costs,"routes":routes})
}
pub fn order(seed: u64) -> Value {
    let a: Vec<_> = (0..64).map(|i| 1 + draw(seed, i, 1) % 4).collect();
    let b: Vec<_> = (0..64).map(|i| 5 + draw(seed, i, 2) % 4).collect();
    let mut out = json!({});
    for arm in [
        "ab",
        "duplicate",
        "ba",
        "mixed",
        "aa",
        "wide",
        "wide_reverse",
        "lru",
        "lru_reverse",
    ] {
        let reverse = arm == "ba" || arm.ends_with("reverse");
        let cap = if arm.starts_with("wide") { 8 } else { 4 };
        let lru = arm.starts_with("lru");
        let sequence = match arm {
            "mixed" => a.iter().zip(&b).flat_map(|(&x, &y)| [x, y]).collect(),
            "aa" => [a.clone(), a.clone()].concat(),
            _ if reverse => [b.clone(), a.clone()].concat(),
            _ => [a.clone(), b.clone()].concat(),
        };
        let mut lib = vec![];
        let mut cost = 0;
        for k in sequence {
            cost += insert(&mut lib, k, cap, lru) + 5;
        }
        let mut phases = vec![];
        for i in 0..=256 {
            if [0, 4, 32, 256].contains(&i) {
                phases.push(probes(&lib, seed, false));
            }
            if i < 256 {
                cost += insert(&mut lib, 1 + draw(seed, i + 200, 0) % 8, cap, lru) + 5;
            }
        }
        phases.push(probes(&lib, seed, true));
        out[arm] = json!({"loss":cost,"phases":phases});
    }
    assert_eq!(out["ab"], out["duplicate"]);
    out
}

#[derive(serde::Serialize, serde::Deserialize)]
struct Offer {
    origin: u64,
    version: u8,
    degrees: bool,
    key: usize,
    #[serde(default)]
    body: usize,
    uses: usize,
}
fn validate(o: &Offer, version: u8, has_f: bool) -> bool {
    o.degrees
        && o.version == version
        && has_f
        && (1..=12).contains(&o.key)
        && o.body == o.key
        && (0..181).all(|x| apply(o.body, x, true) == apply(o.key, x, false))
}
pub fn transfer(seed: u64) -> Value {
    let mut donor = vec![];
    let mut counts = [0; 13];
    let mut training = 0;
    for i in 0..64 {
        let k = 1 + draw(seed, i, 0) % 4;
        counts[k] += 1;
        training += insert(&mut donor, k, 4, false) + 5;
    }
    let mut out = json!({});
    for arm in [
        "local",
        "import",
        "recipe",
        "evidence",
        "recommend",
        "remote",
        "copy",
        "shared",
    ] {
        let (mut total, mut cells) = (0, vec![]);
        for env in [
            "same", "disjoint", "overlap", "revision", "missing", "small",
        ] {
            let cap = if env == "small" { 2 } else { 4 };
            let version = if env == "revision" { 2 } else { 1 };
            let mut book = vec![];
            let mut imported = vec![];
            let (mut bytes, mut audit, mut build, mut refused, mut hits, mut remote, mut wasted) =
                (0, 0, 0, 0, 0, 0, 0);
            let mut used = vec![];
            for &k in &donor {
                if matches!(arm, "local" | "remote" | "shared") {
                    continue;
                }
                let offer = Offer {
                    origin: seed,
                    version: 1,
                    degrees: true,
                    key: k,
                    body: k,
                    uses: counts[k],
                };
                if arm == "recommend" || arm == "evidence" {
                    bytes += if arm == "recommend" { 1 } else { 9 };
                    continue;
                }
                let mut packet = serde_json::to_value(&offer).unwrap();
                if arm == "recipe" {
                    packet.as_object_mut().unwrap().remove("body");
                }
                let payload = serde_json::to_vec(&packet).unwrap();
                bytes += payload.len();
                let mut received: Offer = serde_json::from_slice(&payload).unwrap();
                if arm == "recipe" {
                    received.body = received.key;
                    build += 24;
                }
                let ok = if arm == "copy" {
                    version == 1 && env != "missing"
                } else {
                    audit += 1;
                    if version == 1 && env != "missing" {
                        audit += 181;
                    }
                    validate(&received, version, env != "missing")
                };
                if !ok {
                    refused += 1;
                    continue;
                }
                build += 8 + usize::from(book.len() == cap);
                insert(&mut book, k, cap, false);
                imported.push(k);
            }
            for i in 0..128 {
                let k = 1
                    + draw(seed, i + 100, 0) % 4
                    + match env {
                        "disjoint" => 4,
                        "overlap" => 2,
                        _ => 0,
                    };
                let accessible = donor.contains(&k) && version == 1 && env != "missing";
                let external = accessible && matches!(arm, "shared" | "remote");
                if external {
                    if arm == "remote" {
                        bytes += 4;
                        remote += 1;
                    } else {
                        audit += 1;
                    }
                    hits += 1;
                } else {
                    if book.contains(&k) && imported.contains(&k) {
                        hits += 1;
                        if !used.contains(&k) {
                            used.push(k);
                        }
                    }
                    let price = insert(&mut book, k, cap, false);
                    if price > 0 {
                        imported.retain(|a| book.contains(a));
                    }
                    build += price;
                }
                let x = draw(seed, i, 2) % 181;
                assert_eq!(apply(k, x, true), (x + k) % 181);
            }
            if matches!(arm, "copy" | "import" | "recipe") {
                wasted = donor.len() - refused - used.len();
            }
            let cost = training + 2 * bytes + audit + build + 128 * 5 + remote;
            total += cost;
            cells.push(json!({"env":env,"loss":cost,"bytes":bytes,"validation":audit,"build":build,"refused":refused,"hits":hits,"unused":wasted}));
        }
        out[arm] = json!({"loss":total,"cells":cells,"donor":donor,"origin":seed});
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn receiver() {
        let mut o = Offer {
            origin: 4,
            version: 1,
            degrees: true,
            key: 3,
            body: 3,
            uses: 1000,
        };
        assert!(validate(&o, 1, true));
        assert!(!validate(&o, 2, true));
        assert!(!validate(&o, 1, false));
        o.body = 2;
        assert!(!validate(&o, 1, true));
    }
}
