use ami::memory::{Record, Scope, Space, Status, Store};
use serde_json::{Value, json};
use std::{fs, path::Path};

fn load<T: serde::de::DeserializeOwned>(s: &str) -> Result<T, Status> {
    serde_json::from_slice(&fs::read(s).map_err(|_| Status::Io)?).map_err(|_| Status::Incompatible)
}
pub fn run(args: &[String]) -> Result<Value, Status> {
    // Public scratch CLI has no handles to study namespaces.
    let space = Space::Development;
    let dir = Path::new(env!("CARGO_MANIFEST_DIR")).join("target/r1");
    fs::create_dir_all(&dir).map_err(|_| Status::Io)?;
    let guard = fs::OpenOptions::new()
        .create(true)
        .truncate(false)
        .write(true)
        .open(dir.join("development.lock"))
        .map_err(|_| Status::Io)?;
    guard.try_lock().map_err(|_| Status::Conflict)?;
    let path = dir.join("development.bin");
    let mut store = match fs::read(&path) {
        Ok(data) => Store::restore(space, &data)?,
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => {
            Store::new(space, 1024, 4 * 1024 * 1024)
        }
        _ => return Err(Status::Io),
    };
    let parse = |s: &str| s.parse::<u64>().map_err(|_| Status::Incompatible);
    let out = match args {
        [a] if a == "stats" => {
            return Ok(json!({"records":store.stats()[0],"encoded_bytes":store.stats()[1]}));
        }
        [a] if a == "list" => return Ok(json!(store.ids(space)?)),
        [a, id] if a == "inspect" => return Ok(json!(store.inspect(space, id)?)),
        [a, id, file, t, input] if a == "replay" => {
            let scope: Scope = load(file)?;
            let entry = store.retrieve(space, id, &scope, parse(t)?)?;
            let ami::memory::Experience::Procedure { task } = entry.record.data else {
                return Err(Status::Incompatible);
            };
            let current: ami::a2::Input = load(input)?;
            if scope.frame != current.expected.context.frame
                || scope.units != "milli-C"
                || scope.hardware != "cpu"
                || scope.implementation != "a2.v1"
                || scope.workload
                    != format!(
                        "panel.{}",
                        serde_json::to_value(task).unwrap().as_str().unwrap()
                    )
            {
                return Err(Status::Incompatible);
            }
            let result = ami::a2::Template::new(&current, task)
                .and_then(|plan| plan.bind(&current)?.execute());
            return match result {
                Ok(answer) => Ok(json!({"revision":entry.revision,"current":answer})),
                Err(e) => Ok(json!({"status":"refused","reason":e.reason,"kind":e.kind})),
            };
        }
        [a, id, file, t] if matches!(a.as_str(), "retrieve" | "validate") => {
            let scope: Scope = load(file)?;
            let entry = store.retrieve(space, id, &scope, parse(t)?)?;
            return Ok(
                json!({"status":"valid","match":"exact scope and live revision","entry":entry}),
            );
        }
        [a, file] if a == "record" => json!(store.put(space, load::<Record>(file)?, None)?),
        [a, file, v] if a == "supersede" => {
            json!(store.put(space, load(file)?, Some(parse(v)?))?)
        }
        [a, id] if a == "invalidate" || a == "delete" => json!(store.delete(space, id)?),
        [a, t] if a == "expire" => json!(store.expire(space, parse(t)?)?),
        _ => return Err(Status::Incompatible),
    };
    store.save(&path)?;
    Ok(json!({"result":out}))
}
