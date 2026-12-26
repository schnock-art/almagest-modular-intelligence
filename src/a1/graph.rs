//! Finite simple graphs. Node identifiers are local to one graph.
use serde::{Deserialize, Serialize};
#[derive(Clone, Copy, Debug, Deserialize, Serialize, PartialEq, Eq)]
pub struct Node(pub u8);
#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Edge {
    pub from: Node,
    pub to: Node,
}
#[derive(Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Graph {
    pub nodes: u8,
    pub directed: bool,
    pub edges: Vec<Edge>,
}
#[derive(Clone, Copy, Debug, Serialize, PartialEq, Eq)]
pub struct Path {
    pub len: u8,
    pub nodes: [Option<Node>; 16],
}
impl Graph {
    pub(super) fn valid(&self) -> bool {
        if !(1..=16).contains(&self.nodes) || self.edges.len() > 240 {
            return false;
        }
        let mut seen = [0u16; 16];
        for e in &self.edges {
            let (a, b) = (e.from.0 as usize, e.to.0 as usize);
            if a >= self.nodes as usize
                || b >= self.nodes as usize
                || a == b
                || seen[a] & (1 << b) != 0
            {
                return false;
            }
            seen[a] |= 1 << b;
            if !self.directed {
                seen[b] |= 1 << a;
            }
        }
        true
    }
    // Called only through the validated plan.
    pub(super) fn path(&self, from: Node, to: Node) -> Path {
        let mut parent = [None; 16];
        let mut queue = [from; 16];
        parent[from.0 as usize] = Some(from);
        let (mut head, mut tail) = (0, 1);
        while head < tail {
            let a = queue[head];
            head += 1;
            if a == to {
                break;
            }
            for e in &self.edges {
                let b = if e.from == a {
                    e.to
                } else if !self.directed && e.to == a {
                    e.from
                } else {
                    continue;
                };
                if parent[b.0 as usize].is_none() {
                    parent[b.0 as usize] = Some(a);
                    queue[tail] = b;
                    tail += 1;
                }
            }
        }
        let mut out = Path {
            len: 0,
            nodes: [None; 16],
        };
        let mut cur = to;
        while let Some(p) = parent[cur.0 as usize] {
            out.nodes[out.len as usize] = Some(cur);
            out.len += 1;
            if cur == from {
                break;
            }
            cur = p;
        }
        out.nodes[..out.len as usize].reverse();
        out
    }
    pub(super) fn cycle(&self) -> bool {
        // DFS colours: unseen, active, complete. Depth <= 16.
        fn visit(g: &Graph, a: Node, parent: Option<Node>, col: &mut [u8; 16]) -> bool {
            col[a.0 as usize] = 1;
            for e in &g.edges {
                let b = if e.from == a {
                    e.to
                } else if !g.directed && e.to == a {
                    e.from
                } else {
                    continue;
                };
                if !g.directed && Some(b) == parent {
                    continue;
                }
                let color = col[b.0 as usize];
                match color {
                    1 => return true,
                    0 if visit(g, b, Some(a), col) => return true,
                    _ => {}
                }
            }
            col[a.0 as usize] = 2;
            false
        }
        let mut col = [0; 16];
        (0..self.nodes).any(|n| col[n as usize] == 0 && visit(self, Node(n), None, &mut col))
    }
}
