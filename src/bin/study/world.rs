use ami::{Representation, experience::*, m32::*};

pub fn draw(seed: u64, i: usize, k: usize) -> usize {
    let mut x = seed.wrapping_add(0x9e3779b97f4a7c15u64.wrapping_mul((1 + i * 64 + k) as u64));
    x = (x ^ (x >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
    x = (x ^ (x >> 27)).wrapping_mul(0x94d049bb133111eb);
    ((x ^ (x >> 31)) >> 32) as usize
}
pub fn task(seed: u64, i: usize, stream: &str) -> (Task, Utility) {
    let p = if stream == "fixed" {
        0
    } else {
        draw(seed, i, 3) % 4
    };
    let (reward, error, abstain, tenths, latency, coverage) = [
        (10, 30, 3, 2, 20, 0),
        (10, 5, 1, 10, 7, 0),
        (10, 60, 8, 1, 20, 100),
        (10, 15, 6, 5, 14, 0),
    ][p];
    let u = Utility {
        reward,
        error,
        abstain,
        tenths: if stream == "fixed" { 0 } else { tenths },
        latency,
        workspace: 16,
        coverage,
    };
    let t = Task {
        threshold: [30, 90, 150][draw(seed, i, 1) % 3]
            + if stream == "transfer" && i >= 512 {
                15
            } else {
                0
            },
        domain: if draw(seed, i, 2).is_multiple_of(2) {
            Domain::A
        } else {
            Domain::B
        },
        request: Request::Both,
        mandatory: false,
        fallback: true,
        budget: Some(latency),
        max_error: None,
    };
    (t, u)
}
pub fn route(j: usize) -> Route {
    let (ticks, u) = [
        (1, 0),
        (2, 35),
        (9, 0),
        (3, 4),
        (1, 40),
        (2, 18),
        (1, 100),
        (2, 0),
        (1, 0),
    ][j];
    let primary = Branch {
        domain: None,
        output: Output::Identity,
        floor: Evidence::Guaranteed(u),
        error: None,
        ticks: Some(ticks),
        revision: 1,
        source: j as u32,
    };
    let fallback = matches!(j, 4 | 5).then_some(Branch {
        source: 100 + j as u32,
        ticks: Some(if j == 4 { 8 } else { 4 }),
        floor: Evidence::Guaranteed(0),
        ..primary
    });
    Route {
        cap: Capability {
            representation: Representation::AngularDistanceDegreesV1,
            degrees: true,
            ecliptic: true,
            depth: 1,
            primary,
            fallback,
        },
        workspace: if j == 7 { 32 } else { 1 },
        coverage: [
            if fallback.is_some() || u == 0 { 100 } else { 0 },
            if u == 0 { 100 } else { 0 },
        ],
    }
}
#[derive(Default, Clone, Copy, Debug, PartialEq)]
pub struct Outcome {
    pub decision: Option<bool>,
    pub ticks: u32,
    pub fb: bool,
}
impl Outcome {
    pub fn index(self) -> usize {
        match self.decision {
            Some(true) => 0,
            Some(false) => 1,
            None => 2,
        }
    }
    pub fn value(self, u: Utility) -> f64 {
        let mut p = [0.; 3];
        p[self.index()] = 1.;
        u.value(p, self.ticks as f64)
    }
}
pub struct World<'a> {
    pub seed: u64,
    pub i: usize,
    pub stream: &'a str,
}
impl World<'_> {
    pub fn execute(&self, r: Route, t: Task) -> Outcome {
        let j = r.cap.primary.source as usize % 9;
        let mut rate = [28, 0, 0, 3, 0, 10, 0, 0, 0][j];
        if j == 3 {
            if t.domain == Domain::B {
                rate = 22
            }
            rate += match self.stream {
                "gradual" => 60 * self.i / 1024,
                "abrupt" if self.i >= 512 => 65,
                _ => 0,
            };
        }
        let mut x = (draw(self.seed, self.i, 0) % 181) as i32;
        for _ in 0..r.cap.depth {
            x = std::hint::black_box(x)
        }
        let y = if draw(self.seed, self.i, 8 + j) % 100 < rate {
            180 - x
        } else {
            x
        };
        let h = t.threshold as i32;
        let u = [0, 35, 0, 4, 40, 18, 100, 0, 0][j];
        let mut pred = if y + u < h {
            Some(true)
        } else if y - u >= h {
            Some(false)
        } else {
            None
        };
        let fb = pred.is_none() && r.cap.chain(t).1;
        let mut ticks = r.cap.depth as u32 + r.cap.primary.ticks.unwrap() as u32;
        if fb {
            ticks += r.cap.fallback.unwrap().ticks.unwrap() as u32;
            pred = Some(if j == 4 { x < h } else { 180 - x < h })
        }
        Outcome {
            decision: pred.map(|b| b == (x < h)),
            ticks,
            fb,
        }
    }
}
// Separate finite-domain reference for actual class reachability in this sensor catalog.
pub fn allowed(r: Route, t: Task, u: Utility) -> bool {
    let c = r.cap;
    let limit = u32::from(t.budget.unwrap_or(u16::MAX));
    let base = c.depth as u32 + c.primary.ticks.unwrap() as u32;
    let total = c
        .fallback
        .map(|f| base + f.ticks.unwrap() as u32)
        .filter(|&v| t.fallback && v <= limit);
    let cost = total.unwrap_or(base);
    let margin = if total.is_some() {
        0
    } else {
        [0, 35, 0, 4, 40, 18, 100, 0, 0][c.primary.source as usize % 9]
    };
    let h = t.threshold as i32;
    c.degrees
        && c.ecliptic
        && c.representation == Representation::AngularDistanceDegreesV1
        && c.primary.domain.is_none_or(|d| d == t.domain)
        && r.workspace <= u.workspace
        && cost <= limit
        && cost <= u.latency.into()
        && (u.coverage == 0 || margin == 0)
        && margin < h
        && h + margin <= 180
}
