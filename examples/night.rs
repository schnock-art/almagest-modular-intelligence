//! Resident A1.1 worker for the private Round 037 runner.
use ami::a1::{
    Request, Truth, Value,
    math::{Data, Registry},
};
use std::io::{self, BufRead};
fn evaluate(reg: &Registry, request: Request) -> Result<f64, &'static str> {
    let plan = reg.plan(&request).map_err(|e| e.reason)?;
    let receipt = plan.execute().map_err(|e| e.reason)?;
    match receipt.answer() {
        Value::Truth(Truth::True) => Ok(1.0),
        Value::Truth(Truth::False) => Ok(0.0),
        Value::Object(i) => match &receipt.objects[i] {
            Data::Real(_, v) => Ok(*v),
            _ => Err("expected scalar"),
        },
        _ => Err("unsupported output"),
    }
}
fn main() {
    let reg = Registry::full();
    for line in io::stdin().lock().lines().map_while(Result::ok) {
        let result = serde_json::from_str::<Vec<Request>>(&line)
            .map_err(|_| "bad requests")
            .and_then(|batch| {
                if batch.len() > 512 {
                    return Err("batch limit");
                }
                batch
                    .into_iter()
                    .map(|r| evaluate(&reg, r))
                    .collect::<Result<Vec<_>, _>>()
            });
        println!("{}", serde_json::to_string(&result).unwrap());
    }
}
#[test]
fn closed_end() {
    let r=serde_json::from_str(r#"{"schema":"ami.a11.v1","domain":"typed.v1","observation":"test","steps":[{"op":"input","data":{"span":[0,1]}},{"op":"input","data":{"span":[1,2]}},{"op":"math","function":"overlap","args":[0,1]}]}"#).unwrap();
    assert_eq!(evaluate(&Registry::full(), r), Ok(1.0));
}
