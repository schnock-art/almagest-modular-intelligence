//! An R4 index is private to one externally assigned task scope. No snapshot import.
//! Source IDs address the caller's immutable archive. Removing a local link revokes reuse.
use crate::{
    abstraction::{Episode, Input, catalogue, discover},
    memory::{Experience, Record, Scope, Space, Store},
};
use std::collections::BTreeMap;
const NS: Space = Space::Semantic;
pub struct Index {
    store: Store,
    scope: Scope,
}
impl Index {
    pub fn build(task: &str, rows: &[Episode]) -> Result<Self, &'static str> {
        if task.is_empty() || task.len() > 64 {
            return Err("task");
        }
        let fit = discover(&catalogue(), rows, false)?;
        let rule = fit
            .accepted()
            .filter(|_| fit.surviving.len() == 1)
            .ok_or("abstain")?;
        let scope = Scope {
            workload: task.into(),
            implementation: "a4.1".into(),
            hardware: "cpu".into(),
            frame: "local".into(),
            units: "ordinal".into(),
        };
        let mut store = Store::new(NS, 513, 1 << 20);
        let receipt = |id: String, source: String, data: Experience, dependencies| Record {
            id,
            scope: scope.clone(),
            source,
            data,
            dependencies,
            created: 0,
            observed: 0,
            expires: 1,
            cost_ns: 0,
        };
        let mut links = BTreeMap::new();
        for row in rows {
            if fit.excluded.contains(&row.input.id) {
                continue;
            }
            let id = format!("src/{}", row.input.id);
            let r = receipt(
                id.clone(),
                row.root.clone(),
                Experience::OrdinalSource {
                    validation: row.check,
                },
                BTreeMap::new(),
            );
            let rev = store.put(NS, r, None).map_err(|_| "source")?;
            links.insert(id, rev);
        }
        store
            .put(
                NS,
                receipt(
                    "rule".into(),
                    "derived".into(),
                    Experience::OrdinalRule { rule },
                    links,
                ),
                None,
            )
            .map_err(|_| "rule")?;
        Ok(Self { store, scope })
    }
    pub fn apply(&self, task: &str, q: &Input) -> Result<bool, &'static str> {
        if self.scope.workload != task {
            return Err("task");
        }
        let e = self
            .store
            .retrieve(NS, "rule", &self.scope, 0)
            .map_err(|_| "revoked")?;
        let Experience::OrdinalRule { rule } = e.record.data else {
            return Err("type");
        };
        rule.execute(q)
    }
    pub fn revoke(&mut self, id: &str) -> Result<usize, &'static str> {
        self.store
            .delete(NS, &format!("src/{id}"))
            .map_err(|_| "source")
    }
    pub fn stats(&self) -> [usize; 2] {
        self.store.stats()
    }
}
