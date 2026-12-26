//! Session-local CPU profiles. No persistence across hosts or executable revisions.
use serde::{Deserialize, Serialize};

#[derive(Clone, Copy, Debug, Deserialize, PartialEq)]
#[serde(rename_all = "lowercase")]
pub enum Policy {
    Off,
    Repeat,
    Full,
    Fixed,
    Batch,
    Static,
    Cache,
    Analytical1,
    Analytical5,
    Adaptive1,
    Adaptive5,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Kernel {
    Scalar,
    Converted,
    Sum(usize),
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct KeyV1 {
    pub kernel: Kernel,
    pub revision: u8,
    pub count: usize,
}

#[derive(Clone, Copy, Debug, Serialize)]
pub struct EstimateV1 {
    pub ns: f64,
    pub last_change_ns: Option<f64>,
    pub age: u32,
    pub observations: u32,
}
pub struct MeasuredNs(pub u64);

#[derive(Clone, Copy, Default)]
struct Slot {
    key: Option<KeyV1>,
    estimate: Option<EstimateV1>,
    skip: u32,
    stable: bool,
}

pub struct MemoryV1 {
    slots: [Slot; 8],
    policy: Policy,
    seed: u32,
}
#[derive(Clone, Copy)]
pub struct PlanV1 {
    pub prediction: Option<EstimateV1>,
    pub watch: bool,
    pub interval: Option<usize>,
    pub calibration: bool,
    index: usize,
}

impl MemoryV1 {
    pub fn new(policy: Policy, seed: u32) -> Self {
        Self {
            slots: [Slot::default(); 8],
            policy,
            seed,
        }
    }
    pub fn schedule(&mut self, key: KeyV1, audit: bool) -> PlanV1 {
        use Policy::*;
        if !audit && matches!(self.policy, Off | Repeat) {
            return PlanV1 {
                prediction: None,
                watch: false,
                interval: None,
                calibration: false,
                index: 0,
            };
        }
        let index = self
            .slots
            .iter()
            .position(|s| s.key == Some(key))
            .or_else(|| self.slots.iter().position(|s| s.key.is_none()))
            .unwrap_or(0);
        let slot = &mut self.slots[index];
        if slot.key != Some(key) {
            *slot = Slot {
                key: Some(key),
                ..Default::default()
            };
        }
        let prediction = slot.estimate;
        let interval = if audit {
            Some(1)
        } else {
            match self.policy {
                Full => Some(1),
                Fixed => Some(16),
                Analytical1 | Analytical5 => prediction.map(|p| {
                    let budget = if self.policy == Analytical1 {
                        0.01
                    } else {
                        0.05
                    };
                    (270. / (budget * p.ns)).ceil().clamp(1., 65536.) as usize
                }),
                _ => None,
            }
        };
        let watch = audit
            || match self.policy {
                Off | Repeat => false,
                Cache => prediction.is_none(),
                Static | Adaptive1 | Adaptive5 => slot.skip == 0,
                _ => true,
            };
        PlanV1 {
            prediction,
            watch,
            interval,
            index,
            calibration: watch
                && (prediction.is_none()
                    || (matches!(self.policy, Adaptive1 | Adaptive5) && !slot.stable)),
        }
    }
    pub fn finish(&mut self, plan: PlanV1, reading: Option<MeasuredNs>) -> bool {
        let s = &mut self.slots[plan.index];
        let Some(reading) = reading else {
            s.skip = s.skip.saturating_sub(1);
            if let Some(p) = &mut s.estimate {
                p.age = p.age.saturating_add(1);
            }
            return false;
        };
        let key = s.key.unwrap();
        let ns = reading.0 as f64 / key.count as f64;
        let change = plan.prediction.map(|p| ns - p.ns);
        let limit = plan.prediction.map_or(0., |p| p.ns * 0.5);
        s.stable = change.is_some_and(|d| d.abs() <= limit);
        s.estimate = Some(EstimateV1 {
            ns,
            last_change_ns: change.map(f64::abs),
            age: 0,
            observations: plan
                .prediction
                .map_or(1, |p| p.observations.saturating_add(1)),
        });
        s.skip = match self.policy {
            Policy::Static => {
                if matches!(key.kernel, Kernel::Scalar | Kernel::Sum(16)) {
                    3
                } else {
                    1
                }
            }
            Policy::Adaptive1 | Policy::Adaptive5 if s.stable => {
                self.seed = self.seed.wrapping_mul(1664525).wrapping_add(1013904223);
                self.seed
                    >> if self.policy == Policy::Adaptive1 {
                        30
                    } else {
                        31
                    }
            }
            _ => 0,
        };
        change.is_some_and(|d| d > limit)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn key(revision: u8) -> KeyV1 {
        KeyV1 {
            kernel: Kernel::Converted,
            count: 100,
            revision,
        }
    }
    #[test]
    fn invalidation_and_override() {
        let mut m = MemoryV1::new(Policy::Cache, 1);
        let p = m.schedule(key(1), false);
        assert!(p.calibration);
        m.finish(p, Some(MeasuredNs(1000)));
        assert!(!m.schedule(key(1), false).watch);
        assert_eq!(m.schedule(key(1), true).interval, Some(1));
        assert!(m.schedule(key(2), false).prediction.is_none());
        let mut a = MemoryV1::new(Policy::Analytical1, 1);
        let p = a.schedule(key(1), false);
        a.finish(p, Some(MeasuredNs(1000)));
        assert_eq!(a.schedule(key(1), false).interval, Some(2700));
    }
    #[test]
    fn sparse_alarm_and_recovery() {
        for seed in 0..64 {
            let mut m = MemoryV1::new(Policy::Adaptive1, seed);
            let mut alarm = None;
            for i in 0..6 {
                let p = m.schedule(key(1), false);
                let t = if i < 2 { 100 } else { 300 };
                if m.finish(p, p.watch.then_some(MeasuredNs(t))) {
                    alarm = Some(i);
                    break;
                }
            }
            assert!(alarm.is_some());
            assert!(m.schedule(key(1), false).calibration);
        }
    }
}
