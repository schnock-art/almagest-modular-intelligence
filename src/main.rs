use ami::{Error, FRAME, Inputs, Observation, Registry, Request, SOLVER};
use serde_json::{Value, json};
use std::{env, fs, hint::black_box, process, time::Instant};

#[derive(serde::Deserialize)]
#[serde(deny_unknown_fields)]
struct PipelineRequest {
    config: ami::m2::Config,
    input: ami::m2::Input,
}
#[derive(serde::Deserialize)]
#[serde(deny_unknown_fields)]
struct AdaptiveRequest {
    config: ami::m21::Config,
    input: ami::m21::Input,
}
#[derive(serde::Deserialize)]
#[serde(deny_unknown_fields)]
struct FovRequest {
    vector: ami::m21::VectorInput,
    centre_deg: f64,
    half_width_deg: f64,
    max_uncertainty_deg: f64,
    trust: ami::m21::TrustPolicy,
}

fn fail(code: &str, message: String) -> Error {
    Error {
        code: code.into(),
        port: None,
        message,
    }
}
fn example(i: usize) -> Request {
    let make = |unit: &str, value| Observation {
        kind: "longitude.v1".into(),
        unit: unit.into(),
        frame: FRAME.into(),
        time: "benchmark".into(),
        value,
    };
    Request {
        schema: "ami.request.v1".into(),
        target: SOLVER.into(),
        inputs: Inputs {
            a: make("deg", (((i % 36000) * 37 % 36000) as f64) / 100.0),
            b: make("turn", (((i % 10000) * 73 % 10000) as f64) / 10000.0),
        },
    }
}
fn bench(n: usize) -> Result<Value, Error> {
    if n == 0 {
        return Err(fail(
            "invalid_iterations",
            "Expected a positive iteration count, received 0.".into(),
        ));
    }
    let registry = Registry::default();
    let p = ami::plan(&example(0), &registry)?;
    let requests: Vec<_> = (0..n).map(example).collect();
    let run = |path: usize, count: usize| -> Result<f64, Error> {
        let mut sum = 0.0;
        // Constructed paths deliberately do not traverse the prebuilt request array.
        #[allow(clippy::needless_range_loop)]
        for i in 0..count {
            let constructed;
            let r = if path < 3 {
                constructed = example(i);
                black_box(&constructed)
            } else {
                black_box(&requests[i])
            };
            let value = match path % 3 {
                0 => {
                    let d = (r.inputs.a.value - r.inputs.b.value * 360.0).abs();
                    d.min(360.0 - d)
                }
                1 => ami::execute(r, &p, &registry)?.value,
                _ => ami::run(r, &registry)?.result.value,
            };
            sum += black_box(value);
        }
        Ok(black_box(sum))
    };
    for path in 0..6 {
        run(path, n.min(1000))?;
    }
    let expected = run(3, n)?;
    let mut times: [Vec<f64>; 6] = Default::default();
    let mut checks: [Vec<f64>; 6] = Default::default();
    for batch in 0..20 {
        for j in 0..6 {
            let path = (j + batch) % 6;
            let start = Instant::now();
            let sum = run(path, n)?;
            times[path].push(start.elapsed().as_secs_f64() * 1e9 / n as f64);
            if !sum.is_finite() || (sum - expected).abs() > 1e-8 {
                return Err(fail(
                    "benchmark_mismatch",
                    format!(
                        "Expected checksum {expected}, received {sum} for path {path}, batch {batch}."
                    ),
                ));
            }
            checks[path].push(sum);
        }
    }
    let names = [
        "inline",
        "reused_plan",
        "planning_and_execution",
        "inline_preconstructed",
        "reused_plan_preconstructed",
        "planning_and_execution_preconstructed",
    ];
    let paths: Vec<_> = (0..6).map(|i| { let mut sorted = times[i].clone(); sorted.sort_by(f64::total_cmp); json!({"path":names[i], "median_ns_per_pair":(sorted[9] + sorted[10])/2.0, "min_ns_per_pair":sorted[0], "max_ns_per_pair":sorted[19], "p95_ns_per_pair":sorted[18], "range_ns_per_pair":[sorted[0],sorted[19]], "batch_ns_per_pair":times[i], "checksum":expected, "batch_checksums":checks[i]}) }).collect();
    Ok(
        json!({"iterations_per_batch": n, "batches":20, "sequence":"a=(i*37 mod 36000)/100 degrees; b=(i*73 mod 10000)/10000 turns", "includes":"paths without _preconstructed include request construction; all exclude JSON, file access and process startup", "percentile":"nearest rank p95 of batch means", "paths":paths, "energy_joules":null, "energy_reason":"No energy meter available."}),
    )
}
fn a2_command(args: &[String]) -> Result<Value, Error> {
    use ami::a2::{self, Input, Route, Task, Template};
    use std::io::Read;
    let usage = || {
        fail("usage","ami a2 list | plan|bind|trace|compare|stream TASK FILE | run|batch TASK FILE fixed|fresh|reuse|text".into())
    };
    if args == ["list"] {
        return Ok(
            json!({"schema":"ami.a2.v1","tasks":a2::TASKS,"routes":["fixed","fresh","reuse","text"]}),
        );
    }
    let [action, name, path, rest @ ..] = args else {
        return Err(usage());
    };
    let task: Task = serde_json::from_value(json!(name)).map_err(|_| usage())?;
    let mut raw = Vec::new();
    fs::File::open(path)
        .and_then(|f| f.take(1048577).read_to_end(&mut raw))
        .map_err(|e| fail("file_error", e.to_string()))?;
    if raw.len() > 1048576 {
        return Err(fail("refused", "file_limit".into()));
    }
    let parse = |e: serde_json::Error| fail("invalid", e.to_string());
    let err = |e: a2::Error| fail(e.kind, e.reason.into());
    let records: Vec<Input> = if matches!(action.as_str(), "stream" | "compare" | "batch") {
        serde_json::from_slice(&raw).map_err(parse)?
    } else {
        vec![serde_json::from_slice(&raw).map_err(parse)?]
    };
    if records.is_empty() || records.len() > 256 {
        return Err(fail("invalid", "record_count".into()));
    }
    let input = &records[0];
    if action == "batch" {
        let [route] = rest else { return Err(usage()) };
        let route: Route = serde_json::from_value(json!(route)).map_err(|_| usage())?;
        let t = if route == Route::Reuse {
            Some(Template::new(input, task).map_err(err)?)
        } else {
            None
        };
        return Ok(json!(
            records
                .iter()
                .map(|r| a2::run(r, task, route, t.as_ref()))
                .collect::<Vec<_>>()
        ));
    }
    if action == "compare" {
        let mut cached = None;
        let mut results = vec![];
        for r in &records {
            let key = &r.expected.context;
            let rebuild = cached.as_ref().is_none_or(|(k, _)| k != key);
            if rebuild {
                cached = Template::new(r, task).ok().map(|t| (key.clone(), t));
            }
            let reference = a2::run(r, task, Route::Fixed, None);
            for route in [Route::Fresh, Route::Reuse, Route::Text] {
                let value = if route == Route::Reuse && cached.is_none() {
                    Template::new(r, task).and_then(|t| t.bind(r)?.execute())
                } else {
                    a2::run(r, task, route, cached.as_ref().map(|(_, t)| t))
                };
                if value != reference {
                    return Err(fail("failed", "route_mismatch".into()));
                }
            }
            if reference.is_ok() {
                cached
                    .as_ref()
                    .unwrap()
                    .1
                    .bind(r)
                    .map_err(err)?
                    .verify_immutable()
                    .map_err(err)?;
            }
            results.push(json!({"source":r.expected.id,"rebuild":rebuild,"result":reference}));
        }
        return Ok(json!(results));
    }
    if action == "run" {
        let [route] = rest else { return Err(usage()) };
        let route: Route = serde_json::from_value(json!(route)).map_err(|_| usage())?;
        let t = if route == Route::Reuse {
            Some(Template::new(input, task).map_err(err)?)
        } else {
            None
        };
        return Ok(json!(a2::run(input, task, route, t.as_ref()).map_err(err)?));
    }
    if !rest.is_empty() {
        return Err(usage());
    }
    let template = Template::new(input, task).map_err(err)?;
    match action.as_str() {
        "plan" => Ok(template.inspect()),
        "bind" => Ok(template.bind(input).map_err(err)?.inspect()),
        "trace" => template.bind(input).map_err(err)?.trace().map_err(err),
        "stream" => Ok(json!(
            records
                .iter()
                .map(|r| template.bind(r).and_then(|b| b.execute()))
                .collect::<Vec<_>>()
        )),
        _ => Err(usage()),
    }
}
fn a1_command(args: &[String], extended: bool) -> Result<Value, Error> {
    use ami::a1::{self, Status, math};
    let registry = extended.then(math::Registry::full);
    if let Some(reg) = &registry {
        match args {
            [cmd] if cmd == "families" => {
                return Ok(json!(
                    reg.entries()
                        .iter()
                        .map(|e| e.family)
                        .collect::<std::collections::BTreeSet<_>>()
                ));
            }
            [cmd] if cmd == "list" => return Ok(json!(reg.entries())),
            [cmd, f] if cmd == "list" => {
                return Ok(json!(
                    reg.entries()
                        .iter()
                        .filter(|e| e.family == f)
                        .collect::<Vec<_>>()
                ));
            }
            [cmd, id] if cmd == "inspect" => {
                return reg
                    .describe(id)
                    .ok_or_else(|| fail("unsupported", id.clone()));
            }
            _ => {}
        }
    }
    use std::io::Read;
    let (action, path) = match args {
        [action] if action == "list" => {
            return Ok(json!(a1::CONTRACTS.iter().map(|c| c.0).collect::<Vec<_>>()));
        }
        [action] if action == "inspect" => return Ok(a1::inspect()),
        [action, path]
            if matches!(action.as_str(), "plan" | "run")
                || extended && matches!(action.as_str(), "trace" | "panel") =>
        {
            (action, path)
        }
        _ => {
            return Err(fail(
                "usage",
                "ami a1 list | inspect | plan FILE | run FILE".into(),
            ));
        }
    };
    let mut raw = Vec::new();
    fs::File::open(path)
        .and_then(|f| f.take(65537).read_to_end(&mut raw))
        .map_err(|e| fail("file_error", e.to_string()))?;
    if raw.len() > 65536 {
        return Err(fail("refused", "A1 request exceeds 65536 bytes".into()));
    }
    let mut evidence = None;
    let r: a1::Request = if action == "panel" {
        let x: ami::a2::Input =
            serde_json::from_slice(&raw).map_err(|e| fail("invalid", e.to_string()))?;
        let request = ami::a2::extended_panel(&x).map_err(|e| fail(e.kind, e.reason.into()))?;
        evidence = Some(x);
        request
    } else {
        serde_json::from_slice(&raw).map_err(|e| fail("invalid", e.to_string()))?
    };
    if !extended && r.schema == "ami.a11.v1" {
        return Err(fail("incompatible", "use a11".into()));
    }
    let error = |e: a1::Error| Error {
        code: match e.status {
            Status::Invalid => "invalid",
            Status::Incompatible => "incompatible",
            Status::Refused => "refused",
            Status::Failed => "failed",
            Status::Impossible => "impossible",
            Status::Insufficient => "insufficient",
            Status::Unsupported => "unsupported",
            Status::Unstable => "unstable",
            Status::Exhausted => "exhausted",
        }
        .into(),
        port: e.step.map(|i| format!("steps[{i}]")),
        message: e.reason.into(),
    };
    let plan = match &registry {
        Some(reg) => reg.plan(&r),
        None => a1::plan(&r),
    }
    .map_err(error)?;
    let mut out = json!({"request":plan.request(),"ports":plan.kinds()});
    if action != "plan" {
        let receipt = plan.execute().map_err(error)?;
        out["values"] = json!(receipt.values());
        out["answer"] = json!(receipt.answer());
        if extended {
            if let Some(x) = evidence {
                out["evidence"] = json!(x);
            }
            out["objects"] = json!(receipt.objects);
            match receipt.answer() {
                a1::Value::Object(i) => out["answer"] = json!(receipt.objects[i]),
                a1::Value::Input(i) => out["answer"] = json!(&r.steps[i]),
                _ => {}
            }
            if action == "run" {
                return Ok(
                    json!({"observation":r.observation,"answer":out["answer"],"port":plan.kinds().last()}),
                );
            }
        }
    }
    Ok(out)
}
fn foundations(args: &[String]) -> Result<Value, Error> {
    use ami::foundations::{PORTS, Program, combine, find};
    use std::io::Read;
    let failure = |s| fail(s, "See docs/a12.md for contracts".into());
    match args {
        [cmd] if cmd == "families" => Ok(json!(
            PORTS
                .iter()
                .map(|e| e.family)
                .collect::<std::collections::BTreeSet<_>>()
        )),
        [cmd] if cmd == "list" => Ok(json!(PORTS)),
        [cmd, id] if cmd == "inspect" || cmd == "properties" => {
            let e = find(id).map_err(failure)?;
            Ok(
                json!({"schema":"ami.math.v1","entry":e,"compatible":ami::foundations::candidates(e.inputs,e.property).collect::<Vec<_>>(),"limits":[64,32],"details":"docs/a12.md"}),
            )
        }
        [cmd, a, b] if cmd == "compare" => {
            let parse = |s: &String| s.parse::<f64>().map_err(|_| failure("invalid"));
            let (x, y) = (parse(a)?, parse(b)?);
            let mut out = json!({});
            for id in [
                "minimum", "product", "luk_and", "maximum", "sum_or", "luk_or", "residuum",
            ] {
                out[id] = json!(combine(id, x, y).map_err(failure)?);
            }
            Ok(out)
        }
        [cmd, path] if matches!(cmd.as_str(), "compose" | "trace" | "evaluate" | "quantify") => {
            let mut bytes = Vec::new();
            fs::File::open(path)
                .and_then(|f| f.take(65537).read_to_end(&mut bytes))
                .map_err(|_| failure("invalid"))?;
            if bytes.len() > 65536 {
                return Err(failure("exhausted"));
            }
            let p: Program =
                serde_json::from_slice(&bytes).map_err(|e| fail("invalid", e.to_string()))?;
            let values = p.plan().and_then(|plan| plan.execute()).map_err(failure)?;
            if cmd == "trace" {
                Ok(json!({"request":p,"values":values}))
            } else {
                Ok(json!({"answer":values.last(),"observation":p.observation}))
            }
        }
        _ => Err(failure("unsupported")),
    }
}
fn command() -> Result<Value, Error> {
    let args: Vec<String> = env::args().skip(1).collect();
    let registry = Registry::default();
    match args.as_slice() {
        [cmd,rest @ ..] if matches!(cmd.as_str(),"math"|"logic"|"fuzzy")=>foundations(rest),
        [cmd,rest @ ..] if cmd=="a2"=>a2_command(rest),
        [cmd,rest @ ..] if cmd=="a1"=>a1_command(rest,false),
        [cmd,rest @ ..] if cmd=="a11"=>a1_command(rest,true),
        [cmd] if cmd == "list" => Ok(ami::module_descriptions()),
        [cmd] if cmd == "m3-contract" => Ok(ami::m3::contracts()),
        [cmd] if cmd == "m301-contract" => Ok(ami::m301::contracts()),
        [cmd,role,radius,input,transform] if cmd=="m31-export" => {
            let role=match role.as_str() {"train"=>ami::m31_data::Role::Train,"early"=>ami::m31_data::Role::EarlyStopping,"tuning"=>ami::m31_data::Role::Tuning,"calibration"=>ami::m31_data::Role::Calibration,"selection"=>ami::m31_data::Role::Selection,_=>return Err(fail("reserved_or_unknown_role","Expected train, early, tuning, calibration, or selection; audit and final roles are sealed.".into()))};
            let radius=match radius.as_str(){"fixed"=>ami::m3::RadiusMode::Fixed,"variable"=>ami::m3::RadiusMode::Variable,_=>return Err(fail("invalid_radius_mode",format!("Expected fixed or variable, received {radius}.")))};
            let input=match input.as_str(){"continuous"=>ami::m3::InputMode::Continuous,"quantized"=>ami::m3::InputMode::Quantized,_=>return Err(fail("invalid_input_mode",format!("Expected continuous or quantized, received {input}.")))};
            let transform=match transform.as_str(){"identity"=>ami::m301::Transform::Identity,"independent_rotations"=>ami::m301::Transform::IndependentRotations,"linear_mix"=>ami::m301::Transform::LinearMix,"nonlinear_shear"=>ami::m301::Transform::NonlinearShear,_=>return Err(fail("invalid_transform",format!("Unknown transform {transform}.")))};
            Ok(json!({"protocol_commit":"cda72db62a371ce8682b7a21659d5ed290ce1054","role":role,"radius":radius,"input":input,"transform":transform,"rows":ami::m31_data::rows(role,radius,input,transform)}))
        }
        [cmd,path] if cmd == "m3-scene" => {
            let text=fs::read_to_string(path).map_err(|e|fail("file_error",e.to_string()))?;
            let spec:ami::m3::SceneSpec=serde_json::from_str(&text).map_err(|e|fail("invalid_json",e.to_string()))?;
            let scene=ami::m3::scene_from_spec(spec).map_err(|_|fail("invalid_scene","Expected finite, in-frame scene parameters and bounded noise.".into()))?;
            Ok(json!({"continuous":ami::m3::source(&scene,ami::m3::InputMode::Continuous),"quantized":ami::m3::source(&scene,ami::m3::InputMode::Quantized),"scene":scene}))
        }
        [cmd, split, mode] if cmd == "m3-data" => {
            let split=match split.as_str() { "train"=>ami::m3::Split::Train,"validation"=>ami::m3::Split::Validation,"held-out"=>ami::m3::Split::HeldOut,"shift"=>ami::m3::Split::Shift,_=>return Err(fail("invalid_split",format!("Expected train or validation, received {split}."))) };
            let mode=match mode.as_str() { "fixed"=>ami::m3::RadiusMode::Fixed,"variable"=>ami::m3::RadiusMode::Variable,_=>return Err(fail("invalid_radius_mode",format!("Expected fixed or variable, received {mode}."))) };
            let data=ami::m3::generate_development(split,mode).map_err(|_| fail("reserved_split","Held-out and shift groups are sealed until candidate selection.".into()))?;
            let rows:Vec<_>=data.iter().map(|scene| json!({"scene":scene,"continuous":ami::m3::source(scene,ami::m3::InputMode::Continuous),"quantized":ami::m3::source(scene,ami::m3::InputMode::Quantized)})).collect();
            Ok(json!({"dataset":ami::m3::DATASET_REVISION,"split":split,"radius_mode":mode,"rows":rows}))
        }
        [cmd, path] if cmd == "m21-run" || cmd == "m21-fov" => {
            let s=fs::read_to_string(path).map_err(|e| fail("file_error", format!("Expected a readable request file; received {e}.")))?;
            let error = |e| { let code=serde_json::to_value(e).expect("serializable error"); fail(code.as_str().unwrap_or("pipeline_error"),format!("M2.1 request rejected: {code}.")) };
            if cmd == "m21-run" {
                let r: AdaptiveRequest=serde_json::from_str(&s).map_err(|e| fail("invalid_json",e.to_string()))?;
                let p=ami::m21::plan(&r.config).map_err(error)?;
                Ok(json!(ami::m21::execute(&r.input,&p).map_err(error)?))
            } else {
                let r: FovRequest=serde_json::from_str(&s).map_err(|e| fail("invalid_json",e.to_string()))?;
                Ok(json!(ami::m21::field_of_view(&r.vector,r.centre_deg,r.half_width_deg,r.max_uncertainty_deg,r.trust).map_err(error)?))
            }
        }
        [cmd, path] if cmd == "m2-run" || cmd == "m2-plan" => {
            let text = fs::read_to_string(path).map_err(|e| fail("file_error", format!("Expected a readable request file; received {e}.")))?;
            let r: PipelineRequest = serde_json::from_str(&text).map_err(|e| fail("invalid_json", format!("Expected a valid pipeline request; received {e}.")))?;
            let registry = ami::m2::Registry::default();
            let map_error = |e| { let code = serde_json::to_value(e).expect("serializable error"); fail(code.as_str().unwrap_or("pipeline_error"), format!("Pipeline rejected request: {code}.")) };
            let p = ami::m2::plan(&r.config, &registry).map_err(map_error)?;
            if cmd == "m2-plan" { Ok(json!(p)) } else { let result = ami::m2::execute(&r.input, &p, &registry).map_err(map_error)?; Ok(json!({"plan":p,"result":result})) }
        }
        [cmd, path] if cmd == "plan" || cmd == "run" => {
            let s = fs::read_to_string(path).map_err(|e| {
                fail(
                    "file_error",
                    format!("Expected a readable request file; received {e}."),
                )
            })?;
            let r = ami::parse_request(&s)?;
            if cmd == "plan" {
                Ok(json!(ami::plan(&r, &registry)?))
            } else {
                Ok(json!(ami::run(&r, &registry)?))
            }
        }
        [cmd, flag, count] if cmd == "bench" && flag == "--iterations" => {
            let n = count.parse().map_err(|_| {
                fail(
                    "invalid_iterations",
                    format!("Expected a positive integer, received {count}."),
                )
            })?;
            bench(n)
        }
        _ => Err(fail(
            "usage",
            "Expected list, plan FILE, run FILE, m2-plan FILE, m2-run FILE, or bench --iterations N.".into(),
        )),
    }
}
fn experiment() -> Result<process::ExitStatus, std::io::Error> {
    let python = env::var_os("AMI_PYTHON").unwrap_or_else(|| {
        if cfg!(windows) {
            "python".into()
        } else {
            "python3".into()
        }
    });
    let script = if env::args().nth(3).is_some_and(|s| {
        s == "m3.3.5"
            || s.starts_with("m3.4")
            || s.starts_with("m3.5")
            || s.starts_with("m3.6")
            || s.starts_with("m3.7")
    }) {
        "experiments/repair.py"
    } else if env::args().nth(3).is_some_and(|s| s.starts_with("m3.3")) {
        "experiments/discovery.py"
    } else if matches!(env::args().nth(3).as_deref(), Some("m3.2.1" | "m3.2.2")) {
        "experiments/study.py"
    } else if env::args().nth(3).as_deref() == Some("m3.2") {
        "experiments/m32.py"
    } else {
        "experiments/experiment.py"
    };
    process::Command::new(python)
        .arg(std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join(script))
        .args(env::args_os().skip(2))
        .status()
}

mod memory_cli;
fn main() {
    let args: Vec<_> = env::args().collect();
    let a3 = args
        .get(1)
        .is_some_and(|x| matches!(x.as_str(), "a3" | "transfer"))
        || (args.get(1).is_some_and(|x| x == "memory")
            && args
                .get(2)
                .is_some_and(|x| matches!(x.as_str(), "search" | "related" | "explain")));
    if !a3 && args.get(1).is_some_and(|x| x == "memory") {
        match memory_cli::run(&args[2..]) {
            Ok(v) => println!("{v}"),
            Err(status) => {
                eprintln!("{}", json!({"status":status}));
                process::exit(1)
            }
        }
        return;
    }
    let b1 = args.get(1).is_some_and(|x| x == "bench")
        && args.get(2).is_some_and(|x| {
            matches!(
                x.as_str(),
                "list" | "prepare" | "sample" | "run" | "review" | "inspect"
            )
        });
    let r1 = args.get(1).is_some_and(|x| x == "r1");
    let e41 = env::args().nth(1).as_deref() == Some("e41");
    let m5 = env::args().nth(1).as_deref() == Some("m5");
    let a4 = args
        .get(1)
        .is_some_and(|x| matches!(x.as_str(), "a4" | "semantic" | "abstraction"));
    let a41 = env::args().nth(1).as_deref() == Some("a41");
    if let Some(
        command @ ("benchmark" | "cache" | "ask" | "language" | "l1" | "l2" | "l21" | "l22" | "l3"
        | "o1" | "draw" | "imagine" | "i1" | "i2" | "i3" | "i4" | "environment"
        | "development" | "analogy" | "knowledge" | "concept" | "variation"
        | "invariant" | "intention" | "composition" | "capability" | "school"
        | "integrate" | "output"),
    ) = env::args().nth(1).as_deref()
    {
        let root = std::path::Path::new(env!("CARGO_MANIFEST_DIR"));
        let python = env::var_os("AMI_PYTHON").unwrap_or_else(|| {
            root.join("target/m4-env/Scripts/python.exe")
                .into_os_string()
        });
        let status = process::Command::new(python)
            .arg(root.join(if matches!(command, "benchmark" | "cache") {
                "experiments/b2_cli.py"
            } else {
                "experiments/l_cli.py"
            }))
            .arg(command)
            .args(env::args_os().skip(2))
            .status();
        process::exit(status.map_or_else(
            |e| {
                eprintln!("{e}");
                1
            },
            |s| s.code().unwrap_or(1),
        ));
    }
    let e42 = env::args().nth(1).as_deref() == Some("e42");
    let e4 = e42
        || a41
        || a4
        || m5
        || a3
        || b1
        || r1
        || e41
        || env::args().nth(1).as_deref() == Some("e4");
    if e4
        || env::args().nth(1).as_deref() == Some("a11")
            && env::args().nth(2).as_deref() == Some("experiment")
    {
        let root = std::path::Path::new(env!("CARGO_MANIFEST_DIR"));
        let python = env::var_os("AMI_PYTHON").unwrap_or_else(|| {
            root.join("target/m4-env/Scripts/python.exe")
                .into_os_string()
        });
        match process::Command::new(python)
            .arg(root.join(if e42 {
                "experiments/e42.py"
            } else if a41 {
                "experiments/a41.py"
            } else if a4 {
                "experiments/a4.py"
            } else if m5 {
                "experiments/m5.py"
            } else if a3 {
                "experiments/a3.py"
            } else if b1 {
                "experiments/b1.py"
            } else if r1 {
                "experiments/r1.py"
            } else if e41 {
                "experiments/e41.py"
            } else if e4 {
                "experiments/e4.py"
            } else {
                "experiments/a11.py"
            }))
            .args(env::args_os().skip(if e4 { 2 } else { 3 }))
            .current_dir(root)
            .status()
        {
            Ok(status) => process::exit(status.code().unwrap_or(1)),
            Err(e) => {
                eprintln!(
                    "{}",
                    json!({"code":"experiment_error","message":e.to_string()})
                );
                process::exit(1)
            }
        }
    }
    if env::args().nth(1).as_deref() == Some("vision-core") {
        use std::io::{self, BufRead, Write};
        let mut engine = ami::perception::Planner::default();
        for line in io::stdin().lock().lines().map_while(Result::ok) {
            let v = serde_json::from_str(&line)
                .and_then(|v| ami::perception::rpc(&mut engine, v))
                .unwrap_or_else(|e| json!({"refusal":"invalid_contract","detail":e.to_string()}));
            println!("{v}");
            if io::stdout().flush().is_err() {
                break;
            }
        }
        return;
    }
    if env::args().nth(1).as_deref() == Some("vision")
        || (env::args().nth(1).as_deref() == Some("experiment")
            && env::args().nth(3).is_some_and(|s| s.starts_with("m4.")))
    {
        let root = std::path::Path::new(env!("CARGO_MANIFEST_DIR"));
        let local = root.join(if cfg!(windows) {
            "target/m4-env/Scripts/python.exe"
        } else {
            "target/m4-env/bin/python"
        });
        let python = env::var_os("AMI_VISION_PYTHON").unwrap_or_else(|| {
            if local.is_file() {
                local.into_os_string()
            } else if cfg!(windows) {
                "python".into()
            } else {
                "python3".into()
            }
        });
        let status = process::Command::new(python)
            .arg(root.join("perception/cli.py"))
            .args(env::args_os().skip(1))
            .env("AMI_CORE", env::current_exe().unwrap())
            .status();
        match status {
            Ok(s) => process::exit(s.code().unwrap_or(1)),
            Err(e) => {
                eprintln!("Cannot launch local perception host {e}");
                process::exit(1);
            }
        }
    }

    if env::args().nth(1).as_deref() == Some("experiment") {
        match experiment() {
            Ok(status) => process::exit(status.code().unwrap_or(1)),
            Err(e) => {
                eprintln!(
                    "{}",
                    json!({"error": format!("Cannot start AMI_PYTHON: {e}")})
                );
                process::exit(1);
            }
        }
    }
    match command() {
        Ok(v) => println!("{v}"),
        Err(e) => {
            eprintln!("{}", serde_json::to_string(&e).expect("serializable error"));
            process::exit(1);
        }
    }
}
