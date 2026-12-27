//! R1. An isolated store owns exactly one evaluation namespace.
//! Revisioned links point backwards in insertion order. No target answer type.
use crate::a2::Task;
use serde::{Deserialize, Serialize};
use std::{
    collections::{BTreeMap, BTreeSet},
    fs,
    path::Path,
};

#[derive(Clone, Copy, Serialize, Deserialize, PartialEq, Eq, Debug)]
#[serde(rename_all = "snake_case")]
pub enum Space {
    Development,
    Calibration,
    Regression,
    Confirmatory,
    Transfer,
    Semantic,
}

#[derive(Clone, Serialize, Deserialize, PartialEq, Eq, Debug)]
#[serde(deny_unknown_fields)]
pub struct Scope {
    pub workload: String,
    pub implementation: String,
    pub hardware: String,
    pub frame: String,
    pub units: String,
}
#[derive(Clone, Serialize, Deserialize, PartialEq, Eq, Debug)]
#[serde(rename_all = "snake_case", deny_unknown_fields)]
pub enum Experience {
    OrdinalSource {
        validation: bool,
    },
    OrdinalRule {
        rule: crate::abstraction::Rule,
    },
    Association {
        recipe: crate::transfer::Recipe,
        shape: [usize; 3],
        tag: String,
        accepted: bool,
    },
    Procedure {
        task: Task,
    },
    Percept {
        observation: String,
        correlation: String,
        uncertainty_ppm: u32,
    },
    Decision {
        accept: bool,
    },
    Trial {
        accept: bool,
        baseline: u64,
        alternative: u64,
        setup: u64,
        demand: u64,
        validated: bool,
        reason: String,
        history: Vec<[u64; 2]>,
    },
}
#[derive(Clone, Serialize, Deserialize, PartialEq, Eq, Debug)]
#[serde(deny_unknown_fields)]
pub struct Record {
    pub id: String,
    pub scope: Scope,
    pub source: String,
    pub observed: u64,
    pub created: u64,
    pub expires: u64,
    pub cost_ns: u64,
    pub dependencies: BTreeMap<String, u64>,
    pub data: Experience,
}
#[derive(Clone, Serialize, Deserialize, Debug)]
pub struct Entry {
    pub revision: u64,
    pub record: Record,
}

#[derive(Debug, Copy, Clone, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Status {
    Absent,
    Stale,
    Incompatible,
    Conflict,
    Inaccessible,
    Capacity,
    Corrupt,
    Io,
}
pub type Result<T> = std::result::Result<T, Status>;
#[derive(Serialize, Deserialize)]
pub struct Store {
    space: Space,
    limit: usize,
    byte_limit: usize,
    bytes: usize,
    revision: u64,
    watermark: u64,
    rows: BTreeMap<String, Entry>,
}
impl Record {
    fn belongs(&self, space: Space) -> bool {
        matches!(
            self.data,
            Experience::OrdinalRule { .. } | Experience::OrdinalSource { .. }
        ) == (space == Space::Semantic)
    }
    fn valid(&self) -> bool {
        !self.id.is_empty()
            && !self.source.is_empty()
            && !self.scope.workload.is_empty()
            && !self.scope.hardware.is_empty()
            && !self.scope.implementation.is_empty()
            && self.observed <= self.created
            && self.created < self.expires
            && !self.dependencies.contains_key(&self.id)
            && match &self.data {
                Experience::OrdinalRule { rule } => {
                    self.dependencies.len() >= 10 && crate::abstraction::catalogue().contains(rule)
                }
                Experience::Percept {
                    observation,
                    correlation,
                    uncertainty_ppm,
                } => {
                    !observation.is_empty()
                        && !correlation.is_empty()
                        && *uncertainty_ppm <= 1_000_000
                }
                Experience::Trial {
                    validated,
                    accept,
                    baseline,
                    alternative,
                    reason,
                    ..
                } => {
                    (!accept || *validated)
                        && *baseline > 0
                        && *alternative > 0
                        && !reason.is_empty()
                }
                _ => true,
            }
    }
    pub fn size(&self) -> usize {
        serde_json::to_vec(self).expect("finite record").len()
    }
    pub fn independent(&self, other: &Self) -> bool {
        matches!((&self.data,&other.data),
          (Experience::Percept{observation:a,correlation:b,..},Experience::Percept{observation:c,correlation:d,..})
          if self.scope==other.scope && a!=c && b!=d && self.source!=other.source)
    }
}
impl Store {
    pub fn new(space: Space, limit: usize, byte_limit: usize) -> Self {
        Self {
            space,
            limit,
            byte_limit,
            bytes: 0,
            revision: 0,
            watermark: 0,
            rows: BTreeMap::new(),
        }
    }
    pub fn stats(&self) -> [usize; 2] {
        [self.rows.len(), self.bytes]
    }
    fn access(&self, space: Space) -> Result<()> {
        if self.space != space {
            return Err(Status::Inaccessible);
        }
        Ok(())
    }
    pub fn inspect(&self, space: Space, id: &str) -> Result<&Entry> {
        self.access(space)?;
        self.rows.get(id).ok_or(Status::Absent)
    }
    pub fn retrieve(&self, space: Space, id: &str, scope: &Scope, now: u64) -> Result<&Entry> {
        let e = self.inspect(space, id)?;
        if &e.record.scope != scope {
            return Err(Status::Incompatible);
        }
        if now < self.watermark || now < e.record.created || now >= e.record.expires {
            return Err(Status::Stale);
        }
        Ok(e)
    }
    fn links(&self, r: &Record) -> bool {
        r.dependencies.iter().all(|(id, v)| {
            self.rows.get(id).is_some_and(|e| {
                e.revision == *v && e.record.expires >= r.expires && e.record.created <= r.created
            })
        })
    }
    pub fn put(&mut self, space: Space, r: Record, previous: Option<u64>) -> Result<u64> {
        self.access(space)?;
        if !r.belongs(space) {
            return Err(Status::Incompatible);
        }
        if !r.valid() {
            return Err(Status::Incompatible);
        }
        if r.created < self.watermark || !self.links(&r) {
            return Err(Status::Stale);
        }
        let old = self.rows.get(&r.id);
        if old.map(|x| x.revision) != previous {
            return Err(Status::Conflict);
        }
        let bytes = self.bytes - old.map_or(0, |x| x.record.size()) + r.size();
        if bytes > self.byte_limit || (old.is_none() && self.rows.len() >= self.limit) {
            return Err(Status::Capacity);
        }
        let revision = self.revision.checked_add(1).ok_or(Status::Capacity)?;
        if previous.is_some() {
            let removed = self.descendants(&r.id);
            if r.dependencies.keys().any(|k| removed.contains(k)) {
                return Err(Status::Conflict);
            }
            self.drop_keys(removed);
        }
        self.revision = revision;
        self.watermark = r.created;
        self.bytes += r.size();
        self.rows.insert(
            r.id.clone(),
            Entry {
                revision,
                record: r,
            },
        );
        Ok(revision)
    }
    fn descendants(&self, id: &str) -> BTreeSet<String> {
        let mut gone = BTreeSet::from([id.to_owned()]);
        loop {
            let n = gone.len();
            for (k, e) in &self.rows {
                if e.record.dependencies.keys().any(|key| gone.contains(key)) {
                    gone.insert(k.clone());
                }
            }
            if gone.len() == n {
                return gone;
            }
        }
    }
    fn drop_keys(&mut self, keys: BTreeSet<String>) {
        for k in keys {
            if let Some(e) = self.rows.remove(&k) {
                self.bytes -= e.record.size();
            }
        }
    }
    pub fn delete(&mut self, space: Space, id: &str) -> Result<usize> {
        self.inspect(space, id)?;
        let keys = self.descendants(id);
        let n = keys.len();
        self.drop_keys(keys);
        Ok(n)
    }
    pub fn expire(&mut self, space: Space, now: u64) -> Result<usize> {
        self.access(space)?;
        if now < self.watermark {
            return Err(Status::Stale);
        }
        self.watermark = now;
        let n = self.rows.len();
        // Child expiry cannot exceed its parents' expiry.
        self.rows.retain(|_, e| {
            if e.record.expires <= now {
                self.bytes -= e.record.size();
                false
            } else {
                true
            }
        });
        Ok(n - self.rows.len())
    }
    pub fn ids(&self, space: Space) -> Result<Vec<&str>> {
        self.access(space)?;
        Ok(self.rows.keys().map(String::as_str).collect())
    }
    pub fn snapshot(&self) -> Vec<u8> {
        let mut data = serde_json::to_vec(self).unwrap();
        let h = checksum(&data);
        data.extend_from_slice(&h.to_le_bytes());
        data.extend_from_slice(b"R1v1");
        data
    }
    pub fn restore(space: Space, blob: &[u8]) -> Result<Self> {
        if blob.len() < 12 || !blob.ends_with(b"R1v1") {
            return Err(Status::Corrupt);
        }
        let (data, end) = blob.split_at(blob.len() - 12);
        if checksum(data).to_le_bytes() != end[..8] {
            return Err(Status::Corrupt);
        }
        let s: Self = serde_json::from_slice(data).map_err(|_| Status::Corrupt)?;
        s.access(space)?;
        let mut size = 0;
        let mut revisions = BTreeSet::new();
        for (id, e) in &s.rows {
            let r = &e.record;
            if id != &r.id
                || !r.belongs(space)
                || !r.valid()
                || !s.links(r)
                || e.revision == 0
                || e.revision > s.revision
                || !revisions.insert(e.revision)
                || r.created > s.watermark
                || r.dependencies.values().any(|v| *v >= e.revision)
            {
                return Err(Status::Corrupt);
            }
            size += r.size();
        }
        if s.rows.len() > s.limit || size != s.bytes || size > s.byte_limit {
            return Err(Status::Corrupt);
        }
        Ok(s)
    }
    pub fn save(&self, path: &Path) -> Result<()> {
        use std::io::Write;
        let tmp = path.with_extension("pending");
        let mut file = fs::File::create(&tmp).map_err(|_| Status::Io)?;
        file.write_all(&self.snapshot())
            .and_then(|_| file.sync_all())
            .map_err(|_| Status::Io)?;
        drop(file);
        fs::rename(tmp, path).map_err(|_| Status::Io)
    }
}
// Accidental damage detector for trusted local snapshots. No authentication.
fn checksum(b: &[u8]) -> u64 {
    b.iter().fold(14695981039346656037, |x, y| {
        (x ^ u64::from(*y)).wrapping_mul(1099511628211)
    })
}
