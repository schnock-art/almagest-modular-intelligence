use crate::world::draw;
use serde_json::{Value, json};
#[derive(Default)]
pub struct Monitor {
    pub contract: bool,
    pub disagreement: bool,
    pub drift: bool,
    pub feedback: bool,
    window: std::collections::VecDeque<i32>,
}
impl Monitor {
    pub fn observe(&mut self, x: i32, valid: bool, disagreement: bool, feedback: Option<bool>) {
        self.window.push_back(x);
        if self.window.len() > 8 {
            self.window.pop_front();
        }
        self.contract |= !valid;
        self.disagreement |= disagreement;
        self.drift |= self.window.len() == 8 && self.window.iter().sum::<i32>().abs() > 120;
        self.feedback |= feedback == Some(false);
    }
    pub fn confirmed(&self) -> bool {
        self.contract || self.feedback
    }
}
pub fn run(seed: u64) -> Value {
    let mut rows = json!({});
    for name in [
        "healthy",
        "shift",
        "announced",
        "extreme",
        "misleading",
        "unit",
        "frame",
        "swap",
        "scale",
        "offset",
        "normalization",
        "drift",
        "precision",
        "threshold",
        "gain",
        "upstream",
        "missing",
        "partial",
        "version",
        "intermittent",
    ] {
        let mut signals = [None; 5];
        let mut delayed = [None; 48];
        let mut detector = Monitor::default();
        let mut labels = 0;
        let start = std::time::Instant::now();
        for i in 0..48 {
            let (mut x, mut y) = (
                (draw(seed, i, 0) % 81) as i32 - 40,
                (draw(seed, i, 1) % 81) as i32 - 40,
            );
            match name {
                "extreme" => {
                    x = 40;
                    y = -40
                }
                "shift" => x += 20,
                _ => (),
            }
            let truth = x - y;
            let h = if name == "announced" { 10 } else { 0 };
            let available = name != "missing" && !(name == "partial" && i % 4 == 0);
            let z = match name {
                "unit" => truth * 60,
                "frame" | "swap" => -truth,
                "scale" => truth * 2,
                "offset" => truth + 5,
                "normalization" => truth / 2,
                "drift" => truth + (i / 4) as i32,
                "precision" => truth.div_euclid(8) * 8,
                "gain" => -2 * truth,
                "upstream" => -x - y,
                "intermittent" if i % 11 == 0 => truth + 7,
                _ => truth,
            };
            let answer = z >= if name == "threshold" { 12 } else { h };
            if i % 6 == 0 && available {
                delayed[i + 3] = Some((z, answer) == (truth, truth >= h));
                labels += 1;
            }
            let other = truth + if name == "misleading" { 3 } else { 0 };
            detector.observe(
                x,
                available && name != "version",
                available && (z, answer) != (other, other >= h),
                delayed[i],
            );
            for (slot, active) in signals.iter_mut().zip([
                detector.contract,
                detector.disagreement,
                detector.drift,
                detector.feedback,
                detector.confirmed(),
            ]) {
                if active {
                    slot.get_or_insert(i + 1);
                }
            }
        }
        rows[name] = json!({"first":signals,"labels":labels,"ns":start.elapsed().as_nanos()as u64});
    }
    rows
}
