use super::*;
use petgraph::{
    algo,
    data::Element,
    graph::{DiGraph, NodeIndex, UnGraph},
};
pub(super) fn eval(f: Function, a: &Args<'_>) -> R<Out> {
    use Function::*;
    if f == Cost {
        let Data::Route { cost, .. } = a.data(0) else {
            unreachable!()
        };
        return Ok(integer(*cost as i64));
    }
    let Data::Network {
        nodes,
        directed,
        edges,
    } = a.data(0)
    else {
        unreachable!()
    };
    let n = *nodes as usize;
    let id = |v: u32| NodeIndex::new(v as usize);
    if matches!(f, Matching | Spanning) || (!directed && f == WeightedCycle) {
        let mut g = UnGraph::<(), u32>::default();
        for _ in 0..n {
            g.add_node(());
        }
        for &[u, v, w] in edges {
            g.add_edge(id(u), id(v), w);
        }
        if f == Matching {
            let m = algo::maximum_matching(&g);
            return Ok(Data::Pairs(
                m.edges()
                    .map(|(u, v)| [u.index() as u32, v.index() as u32])
                    .collect(),
            )
            .into());
        }
        if f == WeightedCycle {
            return Ok(Truth::from(algo::is_cyclic_undirected(&g)).into());
        }
        let mut tree = vec![];
        for item in algo::min_spanning_tree(&g) {
            if let Element::Edge {
                source,
                target,
                weight,
            } = item
            {
                tree.push([source as u32, target as u32, weight]);
            }
        }
        if tree.len() + 1 != n {
            return Err(NONE);
        }
        return Ok(Data::Tree(tree).into());
    }
    let mut g = DiGraph::<(), u64>::default();
    for _ in 0..n {
        g.add_node(());
    }
    for &[u, v, w] in edges {
        g.add_edge(id(u), id(v), w.into());
        if !directed {
            g.add_edge(id(v), id(u), w.into());
        }
    }
    let ids = |v: Vec<NodeIndex>| v.into_iter().map(|x| x.index() as u32).collect::<Vec<_>>();
    Ok(match f {
        Shortest | Flow => {
            let Data::Pair([u, v]) = *a.data(1) else {
                unreachable!()
            };
            let (s, t) = (id(u.into()), id(v.into()));
            if f == Flow {
                return Ok(integer(algo::dinics(&g, s, t).0 as i64));
            }
            let (cost, path) =
                algo::astar(&g, s, |j| j == t, |e| *e.weight(), |_| 0u64).ok_or(NONE)?;
            Data::Route {
                nodes: ids(path),
                cost,
            }
            .into()
        }
        Components => Data::Groups(algo::tarjan_scc(&g).into_iter().map(ids).collect()).into(),
        Topo => Data::Order(ids(algo::toposort(&g, None).map_err(|_| NONE)?)).into(),
        WeightedCycle => Truth::from(algo::is_cyclic_directed(&g)).into(),
        _ => unreachable!(),
    })
}
