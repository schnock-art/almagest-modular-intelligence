use ami::transfer::{Bank, Clause, Goal, Method, Problem, Recipe, Source};
#[test]
fn a_private_bank_can_change_without_touching_its_twin() {
    let baseline = Bank::new().snapshot();
    let mut student = Bank::load(&baseline).unwrap();
    let twin = Bank::load(&baseline).unwrap();
    let example = Clause {
        goal: Goal::Closed,
        ports: vec![2, 6, 9],
        units: vec!["mm".into(); 3],
        frames: vec![1; 3],
        links: vec![[0, 1], [1, 2]],
        directed: true,
        evidence: "local".into(),
        revision: 1,
        tag: "school".into(),
        identity: "student".into(),
    };
    let query = Problem {
        observation: "new".into(),
        clauses: vec![example.clone()],
        budget: 32,
    };
    let before = twin.solve(&query, Method::Hybrid).unwrap().answer;
    student
        .acquire(&Source {
            id: "private".into(),
            recipe: Recipe::Chain,
            example,
        })
        .unwrap();
    assert_ne!(student.snapshot(), baseline);
    assert_eq!(twin.snapshot(), baseline);
    assert_eq!(before, twin.solve(&query, Method::Hybrid).unwrap().answer);
    assert_eq!(Bank::load(&baseline).unwrap().snapshot(), baseline);
}
