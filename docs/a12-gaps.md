# Audit before A1.2 and A1.3

Base 7362782 including PR 33. Enumerated ami a11 list, checked catalogue source and inspected solve_linear, matching, probability, common, for_all and regression. The [A1.1 guide](a11.md) remains authoritative. All 98 entries retained. Family inventory and decisions follow.

| Existing family | Entries | Reuse and boundary |
|---|---:|---|
| A1 |22|Truth, Kleene connectives, gates, integer spatial, bounds, symbolic and path operations. No grade type.|
| Logic |7|Implication, equivalence, polynomial quantification, finite solution intersection and consistency. Need arbitrary typed carriers, relation joins and cardinality with incomplete witnesses.|
| Algebra |10|Keep rational arithmetic, polynomial reduction, substitution and roots. Defer general symbolic rewriting until a consumer supplies equivalence and cost criteria.|
| Linear |18|Use existing nalgebra dense arithmetic, angles, projection, transforms, solve, QR and eigen. Need ordered anchor checks and scale-safe similarity.|
| Geometry |8|Keep conversions, rotation, reframe, polygon containment, boxes, segment and line/plane distances. Add polygon summaries for layouts.|
| Graph |8|Keep petgraph weighted paths, components, cycles, topo, spanning, matching and flow. Need typed composition, closure and bounded checks of supplied correspondences. Defer mapping search and centrality to a specified objective.|
| Probability |9|Reuse intervals, moments, Bayes and independence checks. Add discrete entropy. Do not treat scores as evidence.|
| Statistics |7|Keep median, dispersion, OLS, covariance, correlation and confidence intervals. Defer multivariate fitting until K1 specifies reference rank and validation.|
| Calculus |4|Keep quadrature, minimisation and polynomial calculus. No demonstrated need for numerical differentiation.|
| Temporal |5|Retain order, overlap, change, rate, transitions. Defer dynamic simulation and temporal logic.|

A2 and A3 favour reusable checked plans and exact binding. M3 and A4 caution against learned exclusions. A4.1 motivates deciding a cardinality goal despite unknowns. L1–3 preserve scope and refusal. I3.2 distinguishes calibration from action. F1 and F4 need explicit shape, context and operator choices. K1 needs compatible ordered reference comparisons. Introduce an opt-in companion schema, avoiding any change to frozen plans. Keep higher arity joins, weighted assignment and open-ended planning out until a measured gap justifies their search and representation costs.
