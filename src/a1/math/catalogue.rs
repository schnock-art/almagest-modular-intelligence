use super::*;
#[derive(Debug, Clone, Copy, Serialize)]
pub struct Entry {
    pub id: &'static str,
    pub family: &'static str,
    pub ports: &'static str,
    pub meaning: &'static str,
    pub work: &'static str,
    pub function: Option<Function>,
}
macro_rules! catalogue{
    ($($variant:ident => ($id:literal,$family:literal,$ports:literal,$meaning:literal,$cost:literal),)*)=>{
        #[derive(Debug,Clone,Copy,Serialize,Deserialize,PartialEq,Eq)]
        pub enum Function{$(#[serde(rename=$id)] $variant,)*}
        impl Function{
            pub const ALL:&'static [Function]=&[$(Self::$variant,)*];
            pub fn entry(self)->Entry{
                match self{$(Self::$variant=>Entry{id:$id,family:$family,ports:$ports,meaning:$meaning,work:$cost,function:Some(self)},)*}
            }
            pub fn family(self)->&'static str{self.entry().family}
            pub fn compatible(self,inputs:&[Kind])->bool{infer(self,inputs).is_ok()}
        }
    }
}
catalogue! {
Implies => ("implies","logic","truth,truth -> truth","Kleene not A or B","1"),
Iff => ("iff","logic","truth,truth -> truth","mutual implication","1"),
ForAll => ("for_all","logic","domain,polynomial -> truth","all p(x)<=0, vacuous on empty","nd"),
Exists => ("exists","logic","domain,polynomial -> truth","some p(x)<=0","nd"),
SolveLe => ("solve_le","logic","domain,polynomial -> domain","retain all p(x)<=0","nd"),
Common => ("common","logic","domain,domain -> domain","intersect ordered solutions","n log m"),
Consistent => ("consistent","logic","domain -> truth","nonempty witness set","1"),
Singleton => ("singleton","algebra","count interval -> rational","exact singleton only, abstain on nonzero width","1"),
RatAdd => ("rat_add","algebra","rational,rational -> rational","exact sum","bigint"),
RatMul => ("rat_mul","algebra","rational,rational -> rational","exact product","bigint"),
RatDiv => ("rat_div","algebra","rational,rational -> rational","quotient, nonzero divisor","bigint"),
RatLess => ("rat_less","algebra","rational,rational -> truth","strict order","bigint"),
Canonical => ("canonical","algebra","polynomial -> polynomial","reduce coefficients and trim high zeros","d"),
Substitute => ("substitute","algebra","polynomial,rational -> rational","Horner evaluation","d"),
PolyAdd => ("poly_add","algebra","polynomial,polynomial -> polynomial","coefficient sum","d"),
PolyMul => ("poly_mul","algebra","polynomial,polynomial -> polynomial","convolution, degree <=16","d^2"),
RootsReal => ("roots_real","algebra","polynomial -> roots","degree 1 or 2, distinct ordered real f64 roots","1"),
VecAdd => ("vec_add","linear","vector,vector -> vector","equal shape and space, sum","n"),
VecSub => ("vec_sub","linear","vector,vector -> vector","equal shape and space, difference","n"),
Scale => ("scale","linear","vector,real -> vector","dimensionless factor","n"),
Dot => ("dot","linear","vector,vector -> real","dimensionless inner product, same space","n"),
Cross => ("cross","linear","vector,vector -> vector","oriented dimensionless 3D cross product","1"),
Norm => ("norm","linear","vector -> real","Euclidean length, preserves unit","n"),
Euclidean => ("euclidean","linear","vector,vector -> real","same-space L2 distance","n"),
Angle => ("angle","linear","vector,vector -> radians","nonzero vectors, radians","n"),
Project => ("project","linear","vector,vector -> vector","onto nonzero second vector","n"),
MatAdd => ("mat_add","linear","matrix,matrix -> matrix","same dimensionless shape, sum","nm"),
MatMul => ("mat_mul","linear","matrix,matrix -> matrix","inner dimensions agree","nmk"),
Transpose => ("transpose","linear","matrix -> matrix","exchange rows and columns","nm"),
Det => ("det","linear","matrix -> real","square determinant","n^3"),
Inverse => ("inverse","linear","matrix -> matrix","square invertible, condition check","n^3"),
SolveLinear => ("solve_linear","linear","matrix,vector -> vector","square unique solution, condition check","n^3"),
Apply => ("apply","linear","matrix,vector -> vector","linear transform, retain frame","nm"),
Qr => ("qr","linear","matrix -> parts","square QR, left Q right R","n^3"),
Eigen => ("eigen","linear","matrix -> parts","symmetric, left eigenvectors right diagonal","n^3"),
Coordinates => ("coordinates","geometry","A1 point -> vector","exactly representable signed coordinates only","1"),
Rotate => ("rotate","geometry","vector,radians -> vector","2D about origin, radians","1"),
Reframe => ("reframe","geometry","vector,vector,radians -> vector","rotate 2D source then translate in target unit and frame","1"),
InPolygon => ("in_polygon","geometry","polygon,vector -> truth","closed planar membership","n"),
BoxOf => ("box_of","geometry","polygon -> envelope","axis-aligned lower and upper corners","n"),
SegmentHit => ("segment_hit","geometry","vector x4 -> truth","closed planar segment intersection, nondegenerate","1"),
LineDistance => ("line_distance","geometry","vector x3 -> real","2D point to infinite line through last two","1"),
PlaneDistance => ("plane_distance","geometry","vector x3 -> real","3D point, plane point and nonzero unitless normal","1"),
Shortest => ("shortest","graph","network,pair -> route","minimum nonnegative cost and witness","E log V"),
Cost => ("cost","graph","route -> count interval","exact singleton accumulated weight","1"),
Components => ("components","graph","network -> groups","strong components, connected for undirected","V+E"),
Topo => ("topo","graph","directed network -> order","acyclic precedence order","V+E"),
WeightedCycle => ("weighted_cycle","graph","network -> truth","cycle in simple weighted graph ignoring weights","V+E"),
Spanning => ("spanning","graph","undirected network -> tree","minimum tree, connected required","E log E"),
Matching => ("matching","graph","undirected network -> pairs","maximum cardinality ignoring weights","V^3"),
Flow => ("flow","graph","directed network,pair -> count interval","maximum flow, weights are capacities, distinct terminals","V^2 E"),
IntervalSub => ("interval_sub","probability","interval,interval -> interval","integer enclosure, same non-temperature unit","1"),
IntervalMul => ("interval_mul","probability","interval,interval -> interval","four-corner enclosure on counts","1"),
Expectation => ("expectation","probability","law -> real","dimensionless probability-weighted mean","n"),
Variance => ("variance","probability","law -> real","population second central moment","n"),
Conditional => ("conditional","probability","joint -> real","P(A given B), positive B mass","1"),
Bayes => ("bayes","probability","chance,likelihood -> chance","new evidence only, positive normalizer","1"),
IndependentAnd => ("independent_and","probability","chance,chance -> chance","declared mutual independence and disjoint sources","1"),
Probability => ("probability","probability","chance -> real","explicit extraction of probability magnitude","1"),
RealAbove => ("real_above","probability","real,real -> truth","same unit, strict comparison of stored numbers","1"),
Mean => ("mean","statistics","vector -> real","sample mean of dimensionless observations","n"),
SampleVariance => ("sample_variance","statistics","vector -> real","sample variance with n-1 denominator","n"),
Median => ("median","statistics","vector -> real","central order statistic or middle mean","n log n"),
Covariance => ("covariance","statistics","vector,vector -> real","paired sample covariance","n"),
Correlation => ("correlation","statistics","vector,vector -> real","Pearson correlation, nonconstant pairs","n"),
Regression => ("regression","statistics","vector,vector -> fit","OLS y on nonconstant x, with intercept","n"),
Mean95 => ("mean95","statistics","vector -> estimate","two-sided Student t 95 percent mean CI, iid normal","n"),
Quadrature => ("quadrature","calculus","polynomial,rational,rational -> real","ten-node Gauss Legendre on bounded polynomial","10d"),
Minimize => ("minimize","calculus","polynomial,rational,rational -> rational","leftmost minimizer on closed domain through degree two","bigint"),
Derivative => ("derivative","calculus","polynomial -> polynomial","exact formal derivative","d"),
Integrate => ("integrate","calculus","polynomial,rational,rational -> rational","exact oriented definite integral","d"),
Before => ("before","temporal","span,span -> truth","strict precedence on ms clock","1"),
Overlap => ("overlap","temporal","span,span -> truth","closed intervals touch or overlap","1"),
Change => ("change","temporal","series -> count interval","signed final minus initial observation","1"),
RateOf => ("rate_of","temporal","series -> rate","mean change per second, ms clock","1"),
Transitions => ("transitions","temporal","series -> count interval","number of adjacent state changes","n"),
}
fn name(op: &Op) -> Option<&'static str> {
    Some(match op {
        Op::Input { .. } => return None,
        Op::Math { function, .. } => function.entry().id,
        Op::Truth { .. } => super::super::CONTRACTS[0].0,
        Op::And { .. } => super::super::CONTRACTS[1].0,
        Op::Or { .. } => super::super::CONTRACTS[2].0,
        Op::Not { .. } => super::super::CONTRACTS[3].0,
        Op::Require { .. } => super::super::CONTRACTS[4].0,
        Op::Point { .. } => super::super::CONTRACTS[5].0,
        Op::Vector { .. } => super::super::CONTRACTS[6].0,
        Op::Region { .. } => super::super::CONTRACTS[7].0,
        Op::Translate { .. } => super::super::CONTRACTS[8].0,
        Op::Distance { .. } => super::super::CONTRACTS[9].0,
        Op::Contains { .. } => super::super::CONTRACTS[10].0,
        Op::Intersects { .. } => super::super::CONTRACTS[11].0,
        Op::Interval { .. } => super::super::CONTRACTS[12].0,
        Op::Add { .. } => super::super::CONTRACTS[13].0,
        Op::Above { .. } => super::super::CONTRACTS[14].0,
        Op::Simplify { .. } => super::super::CONTRACTS[15].0,
        Op::Evaluate { .. } => super::super::CONTRACTS[16].0,
        Op::Equivalent { .. } => super::super::CONTRACTS[17].0,
        Op::Graph { .. } => super::super::CONTRACTS[18].0,
        Op::Path { .. } => super::super::CONTRACTS[19].0,
        Op::Reachable { .. } => super::super::CONTRACTS[20].0,
        Op::Cycle { .. } => super::super::CONTRACTS[21].0,
    })
}
pub struct Registry {
    entries: Vec<Entry>,
}
impl Registry {
    pub fn full() -> Self {
        Self::prefix(usize::MAX)
    }
    pub fn prefix(size: usize) -> Self {
        let base = super::super::CONTRACTS.iter().map(|&(id, ports)| Entry {
            id,
            ports,
            family: "a1",
            meaning: ports,
            work: "see A1",
            function: None,
        });
        Self {
            entries: base
                .chain(Function::ALL.iter().map(|f| f.entry()))
                .take(size)
                .collect(),
        }
    }
    pub fn entries(&self) -> &[Entry] {
        &self.entries
    }
    pub fn find(&self, id: &str) -> Option<&Entry> {
        self.entries.iter().find(|e| e.id == id)
    }
    pub fn plan<'a>(&self, r: &'a Request) -> Result<super::super::Plan<'a>, super::super::Error> {
        self.admit(r)?;
        super::super::plan(r)
    }
    pub fn admit(&self, r: &Request) -> Result<(), super::super::Error> {
        for (step, op) in r.steps.iter().take(super::super::LIMIT + 1).enumerate() {
            if name(op).is_some_and(|id| self.find(id).is_none()) {
                return Err(super::super::Error {
                    status: Status::Unsupported,
                    step: Some(step),
                    reason: "not_registered",
                });
            }
        }
        if r.steps.len() > super::super::LIMIT {
            return Err(super::super::Error {
                status: Status::Exhausted,
                step: None,
                reason: "step_limit",
            });
        }
        Ok(())
    }
    pub fn candidates(&self, inputs: &[Kind]) -> impl Iterator<Item = &Entry> {
        self.entries
            .iter()
            .filter(move |e| e.function.is_some_and(|f| f.compatible(inputs)))
    }
    pub fn describe(&self, id: &str) -> Option<serde_json::Value> {
        use Function::*;
        let entry = self.find(id)?;
        let precision = match entry.function {
            None => "A1 exact integer or discrete",
            Some(RootsReal | Quadrature) => "exact input, approximate f64 output",
            Some(IntervalSub | IntervalMul) => "checked integer enclosure, missing propagates",
            Some(Coordinates) => "lossless i64 to f64 up to 2^53",
            Some(RateOf) => "exact differences, f64 counts per second",
            Some(f)
                if matches!(
                    f.family(),
                    "algebra" | "logic" | "graph" | "temporal" | "calculus"
                ) =>
            {
                "exact bounded"
            }
            _ => "binary64 on supplied values, no guaranteed error bound",
        };
        Some(
            serde_json::json!({"contract":entry,"schema":"ami.a11.v1","precision":precision,
            "limits":{"steps":32,"vector":4096,"matrix_side":32,"nodes":64,"edges":512,"degree":16,"domain":256,"polygon":64,"series":1024},
            "provenance":"one observation, ordered argument indices, evidence source bitsets",
            "compatibility":"matching units, frames and shapes unless explicitly transformed; no implicit casts",
            "execution":"deterministic serial CPU on pinned build, no random sampling",
            "failures":["invalid","incompatible","refused","impossible","unsupported","insufficient","unstable","exhausted","failed"],
            "details":"docs/a11.md"}),
        )
    }
    pub fn reserved_bytes(&self) -> usize {
        self.entries.capacity() * std::mem::size_of::<Entry>()
    }
}
