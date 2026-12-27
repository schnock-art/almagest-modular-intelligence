use ami::a1::Truth;
use ami::transfer::*;
fn band() -> Clause {
    Clause {
        goal: Goal::Closed,
        ports: vec![2, 6, 9],
        units: vec!["mm".into(); 3],
        frames: vec![1; 3],
        links: vec![[0, 1], [1, 2]],
        directed: true,
        evidence: "s".into(),
        revision: 1,
        tag: "noise".into(),
        identity: "factory".into(),
    }
}
fn request(c: Clause) -> Problem {
    Problem {
        observation: "current".into(),
        clauses: vec![c],
        budget: 32,
    }
}
#[test]
fn four_routes_and_snapshot() {
    for recipe in [Recipe::Box, Recipe::Chain, Recipe::Order, Recipe::Witness] {
        let mut b = Bank::new();
        for i in 0..2 {
            b.acquire(&Source {
                id: format!("{i}"),
                recipe,
                example: band(),
            })
            .unwrap();
        }
        let bank = Bank::load(&b.snapshot()).unwrap();
        for x in 0..14 {
            let mut c = band();
            c.ports = vec![x, 10, 2];
            c.units[1] = "cm".into();
            c.ports[1] = 1;
            c.links = vec![[2, 0], [0, 1]];
            c.evidence = "fresh".into();
            let r = bank.solve(&request(c), Method::Hybrid).unwrap();
            assert_eq!(r.choices, [recipe]);
            assert_eq!(r.answer, Truth::from((2..=10).contains(&x)));
            assert_eq!(r.maps[0].permutation, [2, 0, 1]);
            assert_eq!(r.candidates[0][0].support, 1);
        }
    }
}
#[test]
fn restricted_extent_and_unknown_evidence() {
    let mut b = Bank::new();
    b.acquire(&Source {
        id: "route".into(),
        recipe: Recipe::Chain,
        example: band(),
    })
    .unwrap();
    let mut c = band();
    c.ports[2] = 100;
    let r = b.solve(&request(c.clone()), Method::Hybrid).unwrap();
    assert_eq!(r.reused, 0);
    assert_eq!(r.candidates[0][0].rejected, Some("graph extent"));
    let mut p = request(c.clone());
    p.clauses.push(c.clone());
    assert_eq!(b.solve(&p, Method::Hybrid).err(), Some("repeated evidence"));
    c.frames[1] = 4;
    assert_eq!(b.solve(&request(c), Method::Hybrid).err(), Some("frame"));
}
#[test]
fn invalid_source_lacks_authority() {
    let mut b = Bank::new();
    let mut sample = band();
    sample.revision = 0;
    b.reject(&Source {
        id: "old".into(),
        recipe: Recipe::Order,
        example: sample,
    })
    .unwrap();
    let r = b.solve(&request(band()), Method::Structural).unwrap();
    assert_eq!(r.reused, 0);
    assert_eq!(r.candidates[0][0].rejected, Some("rejected source"));
}
