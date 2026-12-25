mod replay;
mod utility;
mod world;
fn main() {
    let a: Vec<_> = std::env::args().collect();
    let row = match a[1].as_str() {
        "m3.2.1" => utility::run(a[2].parse().unwrap(), &a[3], &a[4]),
        "m3.2.2" => replay::run(
            a[2].parse().unwrap(),
            &a[3],
            a[4].parse().unwrap(),
            a[5].parse().unwrap(),
        ),
        _ => panic!("unknown study"),
    };
    println!("{row}");
}

#[cfg(test)]
mod tests {
    use super::world::*;
    use ami::experience::*;
    #[test]
    fn delayed() {
        let (t, u) = task(1, 0, "stationary");
        let mut h = History::new(1);
        let k = Key::new(route(0), t, u, Method::Shared);
        let old = h.observe(k, true, false, 2).unwrap();
        let missing = h.observe(k, true, false, 2).unwrap();
        assert_eq!(h.resolve(missing, None), Update::Unavailable);
        assert_eq!(h.get(k).wrong, 0);
        assert_eq!(h.get(k).pending, 1);
        h.observe(Key::new(route(1), t, u, Method::Shared), false, false, 3);
        h.observe(k, false, false, 2);
        assert_eq!(h.resolve(old, Some(true)), Update::Expired);
        assert_eq!(h.get(k).correct, 0);
    }
    #[test]
    fn safety() {
        let rs: Vec<_> = (0..9).map(route).collect();
        let mut h = History::new(16);
        for i in 0..128 {
            let (t, u) = task(32101, i, "stationary");
            let k = Key::new(rs[7], t, u, Method::Shared);
            let ticket = h.observe(k, true, false, 1).unwrap();
            h.resolve(ticket, Some(true));
            let ranking = rank(&rs, t, u, &h, Method::Shared);
            assert!(ranking.candidates[7].is_err());
            for (r, e) in rs.iter().zip(ranking.candidates) {
                assert_eq!(allowed(*r, t, u), e.is_ok());
                if let Ok(v) = e {
                    assert!((v.p.iter().sum::<f64>() - 1.).abs() < 1e-10)
                }
            }
        }
    }
}
